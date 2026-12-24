"""ANKORA Graph entry point: streamlit run app.py"""
import streamlit as st

from ankora import config
from ui import common, marks_page, result_pages, setup_pages

st.set_page_config(page_title=f"{config.APP} | {config.SCHOOL}", page_icon=str(config.LOGO) if config.LOGO.is_file() else "📊", layout="centered")
config.load_env()
common.init_state()
common.header()

PAGES = [setup_pages.welcome, setup_pages.student, setup_pages.exams, marks_page.marks,
         result_pages.graph, result_pages.insights, result_pages.report]
PAGES[st.session_state.step]()

st.markdown(f'<div class="footer">{config.FOOTER}</div>', unsafe_allow_html=True)
