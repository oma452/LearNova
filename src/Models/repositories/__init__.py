"""
Repository classes for database operations.

This module contains repository classes that handle CRUD operations
and complex queries for each model using the Repository pattern.
"""

from .analytics_repository import AnalyticsRepository
from .base import BaseRepository
from .classroom_repository import ClassRoomRepository
from .exam_repository import ExamRepository, ExamResultRepository
from .lesson_repository import LessonChunkRepository, LessonRepository
from .teacher_rating_repository import TeacherRatingRepository
from .user_repository import AdminRepository, ParentRepository, StudentRepository, TeacherRepository

__all__ = [
    "BaseRepository",
    "StudentRepository",
    "TeacherRepository",
    "ParentRepository",
    "AdminRepository",
    "LessonRepository",
    "LessonChunkRepository",
    "ExamRepository",
    "ExamResultRepository",
    "AnalyticsRepository",
    "ClassRoomRepository",
    "TeacherRatingRepository",
]
