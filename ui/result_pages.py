"""Graph, AI insights and PDF report screens."""
from html import escape

import streamlit as st

from ankora import ai, analytics, charts, pdf_report

from . import common


def _stats() -> dict:
    return analytics.analyse(st.session_state.project, st.session_state.absent_zero)


def _show_html(html: str, height: int) -> None:
    if hasattr(st, "iframe"):
        st.iframe(html, height=height)
    else:  # older Streamlit
        import streamlit.components.v1 as components
        components.html(html, height=height)


def graph() -> None:
    p, stats = st.session_state.project, _stats()
    st.subheader("Performance graph")
    if not stats["subjects"]:
        st.info("Enter at least one mark to draw the graph.")
        return common.nav(["No marks entered yet."])
    st.caption("Tap a point for marks. Tap a name in the legend to hide or show that examination.")
    _show_html(charts.graph_html(stats, p), 480)

    st.markdown("**Overall trend**")
    for c in stats["exam_changes"]:
        arrow = "▲" if c["change"] > 0 else "▼" if c["change"] < 0 else "■"
        st.write(f"{arrow} {c['from']} → {c['to']}: {c['change']:+} points")
    names = [e.name for e in p.exams]
    visible = st.multiselect("Examinations in PNG export", names, default=names)
    st.download_button("Download graph (PNG)", charts.graph_png(stats, visible),
                       "performance_graph.png", "image/png")
    common.nav()


def _card(title: str, body: str, delay: float) -> None:
    st.markdown(f'<div class="card" style="animation-delay:{delay}s"><h4>{escape(title)}</h4>{body}</div>',
                unsafe_allow_html=True)


def insights() -> None:
    p, stats = st.session_state.project, _stats()
    st.subheader("Data insights")
    if not stats["subjects"]:
        st.info("Enter marks first.")
        return common.nav(["No marks entered yet."])
    a, b, c = st.columns(3)
    a.metric("Overall", f"{stats['overall_percentage']}%")
    b.metric("Strongest", stats["strongest"])
    c.metric("Needs focus", stats["needs_attention"] or "—")
    for line in analytics.observations(stats):
        st.markdown(f"- {line}")
    st.dataframe([{"Subject": s["subject"], "Avg %": s["average"], "Change": s["change"],
                   "Trend": s["trend"], "Target %": s["next_target"]} for s in stats["subjects"]],
                 hide_index=True, width="stretch")

    st.caption("AI receives only statistics and subject/exam names, never the student's name or roll number.")
    if st.button("Generate AI analysis", type="primary"):
        with st.spinner("Analysing..."):
            result, note = ai.generate(stats, p.student, common.api_key())
        st.session_state.insights = {"data": result.model_dump(), "note": note,
                                     "signature": common.signature(stats)}
        st.session_state.approved = None
        for field in result.model_dump():
            st.session_state.pop(f"rm_{field}", None)

    saved = st.session_state.insights
    if saved and saved["signature"] != common.signature(stats):
        st.warning("Marks or details changed. Generate the analysis again.")
    elif saved:
        st.info(saved["note"])
        for i, (field, value) in enumerate(saved["data"].items()):
            items = value if isinstance(value, list) else [value]
            _card(field.replace("_", " ").title(), "<br>".join(escape(x) for x in items), i * 0.08)
        st.markdown("**Edit and approve remarks**")
        edited = {}
        for field, value in saved["data"].items():
            text = "\n".join(value) if isinstance(value, list) else value
            new = st.text_area(field.replace("_", " ").title(), text, key=f"rm_{field}", max_chars=600)
            edited[field] = [x for x in new.split("\n") if x.strip()] if isinstance(value, list) else new
        if st.button("✓ Approve remarks for PDF"):
            saved["data"] = edited
            st.session_state.approved = {"data": edited, "signature": saved["signature"]}
        approved = st.session_state.approved
        if approved and approved["data"] == edited:
            st.success("Approved. These remarks will appear in the PDF.")
        elif approved:
            st.warning("You edited the remarks. Approve again to use the new text.")
    common.nav()


def _preview(pdf: bytes) -> None:
    try:
        import pypdfium2 as pdfium
        for page in pdfium.PdfDocument(pdf):
            st.image(page.render(scale=1.5).to_pil(), width="stretch")
    except ImportError:
        st.info("Install pypdfium2 to preview here. You can still download the PDF.")


def report() -> None:
    p, stats = st.session_state.project, _stats()
    st.subheader("Result PDF")
    problems = []
    if p.student.missing_fields():
        problems.append("Complete the student details first.")
    if not stats["subjects"]:
        problems.append("Enter marks first.")
    if problems:
        return common.nav(problems)
    if stats["missing"]:
        st.warning(f"{len(stats['missing'])} mark(s) missing. The PDF will say PROVISIONAL.")
    kind = st.radio("Format", list(pdf_report.KINDS), format_func=pdf_report.KINDS.get)
    approved = st.session_state.approved
    remarks = approved["data"] if approved and approved["signature"] == common.signature(stats) else None
    if not remarks and kind != "graph":
        st.info("No approved remarks, so the PDF will not include AI text.")
    try:
        with st.spinner("Building PDF..."):
            pdf = pdf_report.build_pdf(p, stats, kind, remarks, common.bands(),
                                       st.session_state.photo, st.session_state.logo)
    except Exception as exc:
        st.error(f"The PDF could not be created: {exc}")
    else:
        roll = p.student.roll.replace(" ", "_").replace("/", "-")
        st.download_button("⬇ Download PDF", pdf, f"result_{roll}_{kind}.pdf", "application/pdf",
                           type="primary")
        with st.expander("Preview", expanded=True):
            _preview(pdf)
    common.nav()
