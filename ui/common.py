"""Shared session state, theme and navigation."""
import base64
import os

import streamlit as st

from ankora import config
from ankora.models import Project

STEPS = ["Welcome", "Student", "Exams", "Marks", "Graph", "Insights", "Report"]

CSS = f"""
<style>
.block-container {{max-width: 860px; padding: 3.2rem 1rem 2rem; animation: fade .45s ease;}}
@keyframes fade {{from {{opacity:0; transform:translateY(8px);}} to {{opacity:1; transform:none;}}}}
.brand {{text-align:center; margin-bottom:.6rem;}}
.brand b {{display:block; letter-spacing:.14em; font-size:1.15rem;}}
.brand span {{color:{config.ORANGE}; font-size:.85rem;}}
.card {{background:{config.SURFACE}; border:1px solid #30333b; border-radius:14px; padding:14px 16px;
  margin-bottom:10px; box-shadow:0 4px 14px #0005; animation: fade .6s ease both;}}
.card h4 {{color:{config.ORANGE}; margin:0 0 4px; padding:0; font-size:.95rem;}}
.stButton button, .stDownloadButton button {{min-height:46px; border-radius:12px; width:100%;
  transition:transform .15s, box-shadow .15s;}}
.stButton button:hover, .stDownloadButton button:hover {{transform:translateY(-1px);
  box-shadow:0 4px 14px {config.ORANGE}55;}}
.school-logo {{width:76px; height:76px; margin:0 auto 4px; display:block;}}
.avatar {{width:110px; height:110px; border-radius:50%; object-fit:cover; display:block;
  margin:0 auto 8px; border:3px solid {config.ORANGE};}}
.center {{text-align:center; overflow-wrap:anywhere;}}
.center a {{color:{config.ORANGE}; margin:0 8px;}}
.footer {{text-align:center; opacity:.6; font-size:.75rem; margin-top:1.5rem;}}
.stProgress div[role="progressbar"] div {{transition: width .8s ease;}}
</style>
"""


def init_state() -> None:
    defaults = {"project": Project(), "step": 0, "rev": 0, "photo": None,
                "insights": None, "approved": None, "absent_zero": True, "grades_on": False,
                "bands": [(90, "A1"), (80, "A2"), (70, "B1"), (60, "B2"), (50, "C1"), (40, "C2"),
                          (33, "D"), (0, "E")]}
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def replace_project(project: Project) -> None:
    """Load imported data. A new revision number forces every widget to refresh."""
    st.session_state.update(project=project, insights=None, approved=None, photo=None,
                            rev=st.session_state.rev + 1)


def go_to(step: int) -> None:
    st.session_state.step = step
    st.session_state.pop("marks_base", None)


def key(name: str) -> str:
    return f"{name}_{st.session_state.rev}"


def bands():
    return st.session_state.bands if st.session_state.grades_on else None


def signature(stats: dict) -> str:
    """Changes whenever marks or identity change, which cancels remark approval."""
    return repr((st.session_state.project.student.model_dump(), stats["table"], stats["exams"]))


def api_key() -> str | None:
    try:
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:  # no secrets.toml present
        pass
    return os.environ.get("GROQ_API_KEY")


def image_tag(path, css_class: str) -> str:
    """Inline a local image. Returns '' if the file is missing, so the app still runs."""
    if not path.is_file():
        return ""
    kind = "png" if path.suffix == ".png" else "jpeg"
    data = base64.b64encode(path.read_bytes()).decode()
    return f'<img class="{css_class}" alt="" src="data:image/{kind};base64,{data}">'


def header() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="brand">{image_tag(config.LOGO, "school-logo")}<b>{config.SCHOOL}</b>'
                f'<span>{config.APP}</span></div>',
                unsafe_allow_html=True)
    step = st.session_state.step
    st.progress((step + 1) / len(STEPS), text=f"Step {step + 1} of {len(STEPS)}: {STEPS[step]}")


def nav(problems: list[str] | None = None) -> None:
    """Back and Next buttons. Next is blocked while there are problems."""
    step = st.session_state.step
    for problem in problems or []:
        st.warning(problem)
    left, right = st.columns(2)
    if step > 0:
        left.button("← Back", on_click=go_to, args=(step - 1,), key="back")
    if step < len(STEPS) - 1:
        right.button("Next →", type="primary", on_click=go_to, args=(step + 1,),
                     disabled=bool(problems), key="next")
