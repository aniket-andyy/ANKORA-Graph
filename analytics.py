"""All arithmetic lives here. The AI only explains these numbers."""
from statistics import mean, pstdev

from . import config
from .models import Project


def percentage(mark) -> float | None:
    """Percentage for one entry; None if absent, not applicable or missing."""
    if mark.value in ("", "AB", "NA"):
        return None
    return round(float(mark.value) / mark.max * 100, 2)


def grade_for(pct: float | None, bands: list[tuple[float, str]] | None) -> str:
    if pct is None or not bands:
        return ""
    for minimum, grade in sorted(bands, reverse=True):
        if pct >= minimum:
            return grade
    return ""


def analyse(p: Project, absent_as_zero: bool = True) -> dict:
    table = {s.name: {e.name: percentage(p.mark(e.id, s.id)) for e in p.exams} for s in p.subjects}

    exams, missing, absent = [], [], []
    for e in p.exams:
        obtained = maximum = 0.0
        for s in p.subjects:
            m = p.mark(e.id, s.id)
            if m.value == "":
                missing.append(f"{e.name}: {s.name}")
            elif m.value == "AB":
                absent.append(f"{e.name}: {s.name}")
                if absent_as_zero:
                    maximum += m.max
            elif m.value != "NA":
                obtained += float(m.value)
                maximum += m.max
        exams.append({"exam": e.name, "obtained": round(obtained, 2), "maximum": round(maximum, 2),
                      "percentage": round(obtained / maximum * 100, 2) if maximum else None})

    subjects = []
    for name, by_exam in table.items():
        scores = [v for v in by_exam.values() if v is not None]
        if not scores:
            continue
        change = round(scores[-1] - scores[0], 2) if len(scores) > 1 else None
        if change is None:
            trend = "not enough data"
        elif change >= config.CHANGE_THRESHOLD:
            trend = "improving"
        elif change <= -config.CHANGE_THRESHOLD:
            trend = "declining"
        else:
            trend = "steady"
        target = min(100.0, round(scores[-1] + 5, 2))
        subjects.append({"subject": name, "average": round(mean(scores), 2), "latest": scores[-1],
                         "change": change, "trend": trend,
                         "spread": round(pstdev(scores), 2) if len(scores) > 1 else None,
                         "next_target": target, "gap_to_best": round(max(scores) - scores[-1], 2)})

    # Compare neighbouring examinations on the subjects both have, so it is like for like.
    changes = []
    used = [e for e in p.exams if any(row[e.name] is not None for row in table.values())]
    for before, after in zip(used, used[1:]):
        pairs = [(r[before.name], r[after.name]) for r in table.values()
                 if r[before.name] is not None and r[after.name] is not None]
        if pairs:
            delta = round(mean(b for _, b in pairs) - mean(a for a, _ in pairs), 2)
            changes.append({"from": before.name, "to": after.name, "change": delta,
                            "subjects_compared": len(pairs)})

    obtained = sum(e["obtained"] for e in exams)
    maximum = sum(e["maximum"] for e in exams)
    ranked = sorted(subjects, key=lambda s: s["average"], reverse=True)
    spreads = [s["spread"] for s in subjects if s["spread"] is not None]
    return {
        "table": table, "exams": exams, "subjects": subjects, "exam_changes": changes,
        "total_obtained": round(obtained, 2), "total_maximum": round(maximum, 2),
        "overall_percentage": round(obtained / maximum * 100, 2) if maximum else None,
        "strongest": ranked[0]["subject"] if ranked else None,
        "needs_attention": ranked[-1]["subject"] if len(ranked) > 1 else None,
        "improving": [s["subject"] for s in subjects if s["trend"] == "improving"],
        "declining": [s["subject"] for s in subjects if s["trend"] == "declining"],
        "consistency_spread": round(mean(spreads), 2) if spreads else None,
        "missing": missing, "absent": absent,
    }


def observations(stats: dict) -> list[str]:
    """Short data-backed statements for the Insights screen."""
    out = []
    if stats["overall_percentage"] is not None:
        out.append(f"Overall result: {stats['overall_percentage']}%.")
    for c in stats["exam_changes"]:
        verb = "rose" if c["change"] > 0 else "fell" if c["change"] < 0 else "held"
        out.append(f"Average {verb} {abs(c['change'])} points from {c['from']} to {c['to']} "
                   f"({c['subjects_compared']} subjects compared).")
    for s in stats["subjects"]:
        if s["trend"] in ("improving", "declining"):
            out.append(f"{s['subject']}: {s['change']:+} points across examinations.")
    if stats["missing"]:
        out.append(f"{len(stats['missing'])} mark(s) not entered yet, so results are provisional.")
    return out
