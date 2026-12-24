"""Validated data model. A Project holds everything about one student's result."""
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, model_validator

from . import config


def new_id() -> str:
    return uuid4().hex[:8]


def normalise_mark(raw) -> str:
    """Return '' (not entered), 'AB' (absent), 'NA' (not applicable) or a number as text."""
    if raw is None:
        return ""
    text = str(raw).strip().upper()
    if text in ("", "NAN", "NONE"):
        return ""
    if text in ("AB", "A", "ABSENT"):
        return "AB"
    if text in ("NA", "N/A", "-"):
        return "NA"
    try:
        number = float(text)
    except ValueError:
        raise ValueError(f"'{raw}' is not a mark. Use a number, AB or NA.") from None
    if not 0 <= number <= 10000:
        raise ValueError(f"'{raw}' is out of range.")
    return f"{number:g}"


class Mark(BaseModel):
    max: float = Field(100, gt=0, le=10000)
    value: str = ""

    @field_validator("value", mode="before")
    @classmethod
    def clean(cls, v):
        return normalise_mark(v)

    @model_validator(mode="after")
    def within_maximum(self):
        if self.value not in ("", "AB", "NA") and float(self.value) > self.max:
            raise ValueError(f"Marks {self.value} exceed the maximum of {self.max:g}.")
        return self


class Named(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str = Field(max_length=60)


class Exam(Named):
    date: str = ""


class Student(BaseModel):
    name: str = ""
    roll: str = ""
    class_name: str = ""
    section: str = ""
    session: str = ""
    school: str = config.SCHOOL

    @field_validator("school", mode="before")
    @classmethod
    def only_this_school(cls, _):
        return config.SCHOOL  # backups and imports cannot change the school

    def missing_fields(self) -> list[str]:
        labels = {"name": "Student Name", "roll": "Roll Number", "class_name": "Class",
                  "section": "Section", "session": "Academic Session", "school": "School Name"}
        return [label for key, label in labels.items() if not getattr(self, key).strip()]


class Project(BaseModel):
    student: Student = Field(default_factory=Student)
    exams: list[Exam] = Field(default_factory=lambda: [Exam(name=n) for n in config.DEFAULT_EXAMS])
    subjects: list[Named] = Field(default_factory=lambda: [Named(name=n) for n in config.DEFAULT_SUBJECTS])
    marks: dict[str, dict[str, Mark]] = Field(default_factory=dict)  # exam id -> subject id -> mark

    def mark(self, exam_id: str, subject_id: str) -> Mark:
        return self.marks.setdefault(exam_id, {}).setdefault(subject_id, Mark())

    def name_problems(self) -> list[str]:
        problems = []
        for label, items in (("Examination", self.exams), ("Subject", self.subjects)):
            names = [i.name.strip().lower() for i in items]
            if not names:
                problems.append(f"Add at least one {label.lower()}.")
            if "" in names:
                problems.append(f"{label} names cannot be blank.")
            if len(set(names)) != len(names):
                problems.append(f"{label} names must be unique.")
        return problems
