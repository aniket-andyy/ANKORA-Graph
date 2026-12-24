"""Excel import and export (.xlsx with Student and Marks sheets)."""
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

from .models import Exam, Mark, Named, Project, Student

MAX_BYTES = 2 * 1024 * 1024
MARK_HEADERS = ["Examination", "Date", "Subject", "Max Marks", "Marks"]


def _append_text_safe(sheet, row: list) -> None:
    """Write a row, stopping text such as '=1+1' from becoming a live formula."""
    sheet.append(row)
    for cell in sheet[sheet.max_row]:
        if isinstance(cell.value, str):
            cell.data_type = "s"


def export_excel(p: Project) -> bytes:
    wb = Workbook()
    info = wb.active
    info.title = "Student"
    for key, value in p.student.model_dump().items():
        _append_text_safe(info, [key, value])
    sheet = wb.create_sheet("Marks")
    sheet.append(MARK_HEADERS)
    for e in p.exams:
        for s in p.subjects:
            m = p.mark(e.id, s.id)
            _append_text_safe(sheet, [e.name, e.date, s.name, m.max,
                                      float(m.value) if m.value not in ("", "AB", "NA") else m.value])
    for ws in (info, sheet):
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for column in "ABCDE":
            ws.column_dimensions[column].width = 20
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def import_excel(data: bytes) -> Project:
    """Build a Project from an exported workbook. Raises ValueError with a readable message."""
    if len(data) > MAX_BYTES:
        raise ValueError("The file is larger than 2 MB.")
    try:
        wb = load_workbook(BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:
        raise ValueError("This is not a readable .xlsx file.") from exc
    if "Marks" not in wb.sheetnames:
        raise ValueError("The workbook needs a sheet named 'Marks'.")
    rows = wb["Marks"].iter_rows(values_only=True)
    header = [str(c or "").strip() for c in next(rows, [])][:5]
    if header != MARK_HEADERS:
        raise ValueError(f"'Marks' columns must be: {', '.join(MARK_HEADERS)}.")

    exams: dict[str, Exam] = {}
    subjects: dict[str, Named] = {}
    marks: dict[str, dict[str, Mark]] = {}
    for number, row in enumerate(rows, start=2):
        if number > 2000:
            raise ValueError("Too many rows (limit 2000).")
        exam_name, date, subject_name, maximum, value = (list(row) + [None] * 5)[:5]
        if not exam_name and not subject_name:
            continue
        try:
            if not exam_name or not subject_name:
                raise ValueError("Examination and Subject are both required.")
            exam_name, subject_name = str(exam_name).strip(), str(subject_name).strip()
            if hasattr(date, "date"):
                date = date.date().isoformat()
            exam = exams.setdefault(exam_name.lower(), Exam(name=exam_name, date=str(date or "")))
            subject = subjects.setdefault(subject_name.lower(), Named(name=subject_name))
            if subject.id in marks.setdefault(exam.id, {}):
                raise ValueError("Duplicate examination and subject.")
            marks[exam.id][subject.id] = Mark(max=100 if maximum is None else maximum, value=value)
        except ValueError as exc:
            raise ValueError(f"Marks sheet, row {number}: {exc}") from exc
    if not exams:
        raise ValueError("The 'Marks' sheet has no data rows.")

    student = {}
    if "Student" in wb.sheetnames:
        for row in wb["Student"].iter_rows(values_only=True, max_row=20):
            if len(row) >= 2 and row[0] in Student.model_fields and row[1] is not None:
                student[row[0]] = str(row[1])
    return Project(student=Student(**student), exams=list(exams.values()),
                   subjects=list(subjects.values()), marks=marks)
