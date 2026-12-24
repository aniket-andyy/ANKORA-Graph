import json
from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfReader

from ankora import ai, analytics, charts, excel_io, pdf_report
from ankora.models import Exam, Mark, Named, Project, Student

SAMPLE = Path(__file__).parent.parent / "sample_data" / "sample_student.json"


def tiny():
    p = Project(student=Student(name="Asha Kumari", roll="17", class_name="10", section="A", session="2026-27"),
                exams=[Exam(id="e1", name="One"), Exam(id="e2", name="Two")],
                subjects=[Named(id="a", name="Maths"), Named(id="b", name="English")])
    p.marks = {"e1": {"a": Mark(max=50, value=25), "b": Mark(value="AB")},
               "e2": {"a": Mark(value=80), "b": Mark(value=60)}}
    return p


def sample():
    return Project.model_validate_json(SAMPLE.read_text(encoding="utf-8"))


def test_percentages_and_absent_rule():
    stats = analytics.analyse(tiny())
    assert stats["table"]["Maths"] == {"One": 50.0, "Two": 80.0}
    assert stats["exams"][0]["percentage"] == round(25 / 150 * 100, 2)
    assert analytics.analyse(tiny(), absent_as_zero=False)["exams"][0]["percentage"] == 50.0
    assert stats["improving"] == ["Maths"]
    assert stats["exam_changes"][0] == {"from": "One", "to": "Two", "change": 30.0, "subjects_compared": 1}


@pytest.mark.parametrize("kwargs", [{"value": 101}, {"value": -1}, {"value": "abc"},
                                    {"value": "inf"}, {"max": 0}])
def test_bad_marks_rejected(kwargs):
    with pytest.raises(ValueError):
        Mark(**kwargs)


def test_empty_project():
    stats = analytics.analyse(Project())
    assert stats["overall_percentage"] is None and len(stats["missing"]) == 28
    assert ai.fallback(stats)


def test_excel_round_trip_and_bad_files():
    p = tiny()
    p.subjects[0].name = "=1+1"
    back = excel_io.import_excel(excel_io.export_excel(p))
    assert analytics.analyse(back)["table"] == analytics.analyse(p)["table"]
    assert back.student == p.student
    with pytest.raises(ValueError):
        excel_io.import_excel(b"not a workbook")


def test_ai_payload_has_no_identity_and_no_key_falls_back():
    p = tiny()
    p.exams[0].name = "Asha test 17"
    payload = ai.build_payload(analytics.analyse(p), p.student)
    assert "Asha" not in payload and '"17' not in payload and " 17" not in payload
    json.loads(payload)
    assert "No Groq API key" in ai.generate(analytics.analyse(p), p.student, None)[1]


@pytest.mark.parametrize("kind", list(pdf_report.KINDS))
def test_pdfs(kind):
    p = sample()
    stats = analytics.analyse(p)
    pdf = pdf_report.build_pdf(p, stats, kind, ai.fallback(stats).model_dump(), [(0, "E"), (80, "A")])
    text = " ".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)
    assert "BIRPUR" in text and p.student.name in text
    assert ("Teacher Signature" in text) == (kind != "graph")


def test_many_subjects_and_exams():
    p = Project(exams=[Exam(name=f"Test {i}") for i in range(9)],
                subjects=[Named(name=f"A very long subject name number {i}") for i in range(20)])
    for e in p.exams:
        for s in p.subjects:
            p.marks.setdefault(e.id, {})[s.id] = Mark(value=70)
    assert pdf_report.build_pdf(p, analytics.analyse(p), "complete").startswith(b"%PDF")
    assert charts.graph_png(analytics.analyse(p)).startswith(b"\x89PNG")
