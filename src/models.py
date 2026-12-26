from dataclasses import dataclass
from datetime import date


@dataclass
class Workshop:
    id: int
    title: str
    instructor: str
    held_on: date
    capacity: int


@dataclass
class Student:
    student_no: str
    full_name: str
    major: str
    phone: str
    email: str
