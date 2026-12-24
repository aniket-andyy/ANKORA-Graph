"""Interactive Plotly graph for the screen, Matplotlib graph for PNG and PDF."""
from io import BytesIO

from matplotlib.figure import Figure

from . import config

# Draws every line from left to right, once, after the chart loads.
ANIMATE_JS = """
const gd = document.getElementById('{plot_id}');
const full = gd.data.map(t => t.y.slice());
const n = full.length ? full[0].length : 0;
let step = 0;
function draw() {
  step += 1;
  Plotly.restyle(gd, {y: full.map(y => y.map((v, i) => i < step ? v : null))});
  if (step < n) setTimeout(draw, 170);
}
if (n > 1) draw();
"""


def _series(stats: dict):
    subjects = list(stats["table"].keys())
    exams = [e["exam"] for e in stats["exams"]]
    return subjects, [(name, [stats["table"][s][name] for s in subjects]) for name in exams]


def graph_html(stats: dict, project) -> str:
    """Self-contained HTML for the animated chart (Plotly.js comes from its CDN)."""
    import plotly.graph_objects as go

    subjects, series = _series(stats)
    fig = go.Figure()
    for index, (exam, values) in enumerate(series):
        exam_id = project.exams[index].id
        details = []
        for subject in project.subjects:
            m = project.mark(exam_id, subject.id)
            if m.value in ("", "AB", "NA"):
                details.append({"": "Not entered", "AB": "Absent", "NA": "Not applicable"}[m.value])
            else:
                details.append(f"{m.value} / {m.max:g}")
        fig.add_trace(go.Scatter(
            x=subjects, y=values, name=exam, mode="lines+markers", customdata=details,
            line=dict(width=3, color=config.LINE_COLORS[index % len(config.LINE_COLORS)], shape="spline",
                      smoothing=0.6),
            marker=dict(size=9),
            hovertemplate="<b>%{x}</b><br>%{customdata}<br>%{y:.1f}%<extra>%{fullData.name}</extra>"))
    fig.update_layout(
        template="plotly_dark", paper_bgcolor=config.SURFACE, plot_bgcolor=config.SURFACE,
        height=460, margin=dict(l=40, r=12, t=20, b=10), hovermode="closest",
        legend=dict(orientation="h", y=-0.35), yaxis=dict(range=[0, 105], title="%", fixedrange=True),
        xaxis=dict(fixedrange=True, tickangle=-40))
    return fig.to_html(include_plotlyjs="cdn", full_html=True, post_script=ANIMATE_JS,
                       config={"responsive": True, "displayModeBar": False})


def graph_png(stats: dict, visible: list[str] | None = None) -> bytes:
    """White, printer-friendly chart. `visible` limits which examinations are drawn."""
    subjects, series = _series(stats)
    fig = Figure(figsize=(8, 4.4), dpi=180)
    ax = fig.subplots()
    x = range(len(subjects))
    markers = "osD^vP*X"
    for index, (exam, values) in enumerate(series):
        if visible is not None and exam not in visible:
            continue
        ax.plot(x, [float("nan") if v is None else v for v in values], label=exam.replace("$", r"\$"),
                color=config.LINE_COLORS[index % len(config.LINE_COLORS)],
                marker=markers[index % len(markers)], linewidth=2)
    ax.set_xticks(list(x), [s.replace("$", r"\$") for s in subjects], rotation=30, ha="right", fontsize=8)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Percentage")
    ax.grid(axis="y", alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    if ax.lines:
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=8, frameon=False)
    fig.tight_layout()
    buffer = BytesIO()
    fig.savefig(buffer, format="png")
    return buffer.getvalue()
