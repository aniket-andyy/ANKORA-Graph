"""Welcome, student details and examination manager."""
from datetime import date
from io import BytesIO

import streamlit as st
from PIL import Image

from ankora import config, excel_io
from ankora.models import Exam, Project

from . import common


def welcome() -> None:
    st.markdown(f'<div class="card" style="text-align:center"><h2>{config.APP}</h2>'
                f"<p>{config.TAGLINE}</p><small>{config.CREDIT}</small></div>", unsafe_allow_html=True)
    st.button("Start Analysis", type="primary", on_click=common.go_to, args=(1,))
    with st.expander("Restore a saved backup (JSON or Excel)"):
        file = st.file_uploader("Backup file", type=["json", "xlsx"], key=common.key("restore"))
        if file and st.button("Load backup"):
            try:
                data = file.getvalue()
                if len(data) > excel_io.MAX_BYTES:
                    raise ValueError("The file is larger than 2 MB.")
                project = (excel_io.import_excel(data) if file.name.lower().endswith(".xlsx")
                           else Project.model_validate_json(data))
            except ValueError as exc:  # includes Pydantic validation errors
                st.error(f"Could not load: {exc}")
            else:
                common.replace_project(project)
                common.go_to(1)
                st.rerun()


def student() -> None:
    s = st.session_state.project.student
    st.subheader("Student details")
    s.name = st.text_input("Student Name *", s.name, key=common.key("name"), max_chars=60)
    s.roll = st.text_input("Roll Number *", s.roll, key=common.key("roll"), max_chars=20)
    left, right = st.columns(2)
    s.class_name = left.text_input("Class *", s.class_name, key=common.key("class"), max_chars=10)
    s.section = right.text_input("Section *", s.section, key=common.key("section"), max_chars=10)
    s.session = st.text_input("Academic Session *", s.session, placeholder="2026-27",
                              key=common.key("session"), max_chars=15)
    s.school = st.text_input("School Name *", s.school, key=common.key("school"), max_chars=80)

    for label, slot in (("Student photo (optional)", "photo"), ("School logo (optional)", "logo")):
        file = st.file_uploader(label, type=["png", "jpg", "jpeg"], key=common.key(slot))
        if file:
            try:
                image = Image.open(BytesIO(file.getvalue()))
                image.thumbnail((500, 500))
                out = BytesIO()
                image.convert("RGB").save(out, "JPEG")
                st.session_state[slot] = out.getvalue()
            except Exception:
                st.error("That image could not be read.")
        if st.session_state[slot]:
            st.image(st.session_state[slot], width=90)

    missing = s.missing_fields()
    common.nav([f"Please fill in: {', '.join(missing)}"] if missing else [])


def _move(index: int, offset: int) -> None:
    exams = st.session_state.project.exams
    exams[index], exams[index + offset] = exams[index + offset], exams[index]
    st.session_state.insights = None


def _delete(exam_id: str) -> None:
    p = st.session_state.project
    p.exams = [e for e in p.exams if e.id != exam_id]
    p.marks.pop(exam_id, None)
    st.session_state.insights = None


def _add() -> None:
    p = st.session_state.project
    p.exams.append(Exam(name=f"Examination {len(p.exams) + 1}"))


def exams() -> None:
    p = st.session_state.project
    st.subheader("Examinations")
    st.caption("Order them oldest first. Trends follow this order.")
    for i, exam in enumerate(p.exams):
        with st.container(border=True):
            exam.name = st.text_input("Name", exam.name, key=common.key(f"en_{exam.id}"), max_chars=60)
            try:
                current = date.fromisoformat(exam.date) if exam.date else None
            except ValueError:
                current = None
            picked = st.date_input("Date (optional)", current, key=common.key(f"ed_{exam.id}"))
            exam.date = picked.isoformat() if picked else ""
            a, b, c = st.columns(3)
            a.button("↑ Up", key=f"up_{exam.id}", disabled=i == 0, on_click=_move, args=(i, -1))
            b.button("↓ Down", key=f"dn_{exam.id}", disabled=i == len(p.exams) - 1,
                     on_click=_move, args=(i, 1))
            c.button("Delete", key=f"rm_{exam.id}", on_click=_delete, args=(exam.id,))
    st.button("+ Add examination", on_click=_add)
    common.nav(p.name_problems())
