"""Branding, theme and defaults."""
import os
from pathlib import Path

SCHOOL = "S.N. CBSE SCHOOL"
LOCATION = "Birpur"
ADDRESS = "Birpur, Supaul, Bihar – 854340"
WEBSITE = "www.sncbseschoolbirpur.com"
EMAIL = "sncbseschool@gmail.com"
PHONE = "+91 94706 64272"

ASSETS = Path(__file__).resolve().parent.parent / "assets"
LOGO = ASSETS / "school_logo.png"
DEVELOPER_PHOTO = ASSETS / "developer.jpg"
DEVELOPER = {
    "name": "Aniket Sharma (Andyy)",
    "role": "AI/ML Developer",
    "specialization": "Generative AI, RAG & Agentic AI",
    "location": "Supaul, Bihar, India",
    "tagline": "Building Intelligent Solutions for Education.",
    "github": "https://github.com/aniket-andyy",
    "linkedin": "https://www.linkedin.com/in/aniket-sharma-42a700418",
}
APP = "ANKORA Graph"
TAGLINE = "Student Performance Analytics & Smart Result Generation"
CREDIT = "Developed by Aniket Sharma"
FOOTER = f"Powered by Technology | {CREDIT}"

MODEL = "openai/gpt-oss-120b"
ORANGE = "#FF7A1A"
BG = "#121316"
SURFACE = "#1C1E23"
LINE_COLORS = ["#FF7A1A", "#2F9BFF", "#21C37A", "#B268F0", "#F0C420", "#F0506E", "#17C3CE", "#9AA0AA"]

DEFAULT_SUBJECTS = ["English", "Hindi", "Mathematics", "Science",
                    "Social Science", "Computer", "Sanskrit"]
DEFAULT_EXAMS = ["First Term", "Mid Term", "Second Term", "Final Examination"]
CHANGE_THRESHOLD = 5.0  # percentage points before we call it a rise or fall


def load_env(path: str = ".env") -> None:
    """Load KEY=value lines from .env without an extra dependency."""
    file = Path(path)
    if not file.is_file():
        return
    for line in file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))
