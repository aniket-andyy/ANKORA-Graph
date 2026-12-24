"""Subject manager, marks entry and Excel/JSON backup."""
import pandas as pd
import streamlit as st

from ankora import excel_io
from ankora.models import Mark, Named

from . import common


def _delete_subject(subject_id: str) -> None:
    p = st.session_state.project
    p.subjects = [s for s in p.subjects if s.id != subject_id]
    for by_subject in p.marks.values():
        by_subject.pop(subject_id, None)
    st.session_state.pop("marks_base", None)
    st.session_state.insights = None


def _add_subject() -> None:
    p = st.session_state.project
    p.subjects.append(Named(name=f"Subject {len(p.subjects) + 1}"))
    st.session_state.pop("marks_base", None)


def _subject_manager(p) -> None:
    with st.expander(f"Subjects ({len(p.subjects)}): rename, add or remove"):
        for s in p.subjects:
            left, right = st.columns([3, 1], vertical_alignment="bottom")
            name = left.text_input("Subject", s.name, key=common.key(f"sn_{s.id}"), max_chars=60)
            if name != s.name:
                s.name = name
                st.session_state.pop("marks_base", None)
            right.button("✕", key=f"sd_{s.id}", on_click=_delete_subject, args=(s.id,),
                         help=f"Remove {s.name}")
        st.button("+ Add subject", on_click=_add_subject)


def _entry_table(p, exam) -> list[str]:
    """Editable Subject / Max / Marks table. Returns validation errors."""
    cache = st.session_state.setdefault("marks_base", {})
    # The input frame must stay unchanged between reruns, or Streamlit drops edits.
    if exam.id not in cache:
        cache[exam.id] = pd.DataFrame(
            [{"Subject": s.name, "Max": p.mark(exam.id, s.id).max, "Marks": p.mark(exam.id, s.id).value}
             for s in p.subjects])
    edited = st.data_editor(
        cache[exam.id], key=common.key(f"ed_{exam.id}_{len(p.subjects)}"), hide_index=True,
        width="stretch", disabled=["Subject"],
        column_config={"Max": st.column_config.NumberColumn("Max", min_value=1, max_value=10000),
                       "Marks": st.column_config.TextColumn("Marks", help="Number, AB or NA")})
    errors = []
    for subject, row in zip(p.subjects, edited.to_dict("records")):
        maximum = 100 if pd.isna(row["Max"]) else row["Max"]
        try:
            p.marks[exam.id][subject.id] = Mark(max=maximum, value=row["Marks"])
        except ValueError as exc:
            detail = exc.errors()[0]["msg"].removeprefix("Value error, ")
            errors.append(f"{exam.name}, {subject.name}: {detail}")
    return errors


def marks() -> None:
    p = st.session_state.project
    st.subheader("Subjects and marks")
    st.caption("Tap a cell to type. Use AB for absent and NA for not applicable. Blank means not entered.")
    _subject_manager(p)
    problems = p.name_problems()
    if not problems:
        for tab, exam in zip(st.tabs([e.name for e in p.exams]), p.exams):
            with tab:
                errors = _entry_table(p, exam)
                for error in errors:
                    st.error(error + " This entry is not saved.")
                problems += errors
    st.session_state.absent_zero = st.checkbox("Count absent as zero in totals",
                                               st.session_state.absent_zero)
    st.session_state.grades_on = st.checkbox("Show grades (A1 to E bands)", st.session_state.grades_on)

    with st.expander("Excel and JSON backup"):
        if not problems:
            name = f"ankora_{p.student.roll or 'student'}".replace(" ", "_").replace("/", "-")
            st.download_button("Export Excel", excel_io.export_excel(p), f"{name}.xlsx")
            st.download_button("Download JSON backup", p.model_dump_json(indent=2), f"{name}.json")
        file = st.file_uploader("Import Excel (replaces current data)", type=["xlsx"],
                                key=common.key("import"))
        if file and st.button("Import now"):
            try:
                project = excel_io.import_excel(file.getvalue())
            except ValueError as exc:
                st.error(str(exc))
            else:
                if not any((project.student.name, project.student.roll)):
                    project.student = p.student
                common.replace_project(project)
                st.session_state.pop("marks_base", None)
                st.rerun()
    common.nav(problems)
