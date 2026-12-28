# Import all database models for proper relationship resolution
from .associations import ParentStudentLink
from .base import BaseModel
from .teacher_rating_models import TeacherRating
from .user_models import Admin, Parent, Student, Teacher

__all__ = [
    "BaseModel",
    "Student",
    "Teacher",
    "Parent",
    "Admin",
    "ParentStudentLink",
    "TeacherRating",
]
