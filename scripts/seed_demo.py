"""Seed a demo school with clearly fake data.

Creates: 1 admin, 2 teachers, 2 subjects, 1 term, 2 classrooms, 5 students,
1 parent, 4 lessons (one Arabic, from eval/corpus_data.py original passages)
chunked + embedded into pgvector, practice questions and simulated answers
so analytics are not empty. Idempotent: exits if the demo admin exists.

Demo logins (password for all: demo1234):
  admin@demo.learnova / teacher1@demo.learnova / student1@demo.learnova
"""

import asyncio
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))

import importlib  # noqa: E402
import pkgutil  # noqa: E402

from corpus_data import ARABIC, ENGLISH  # noqa: E402
from sqlalchemy import select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

import src.Models.DBSchemes.Schemes as _schemes  # noqa: E402

# Register every mapper: relationships reference classes (e.g.
# PracticeQuestionResponse) that this script does not import directly,
# and SQLAlchemy fails to initialise mappers without them.
for _mod in pkgutil.iter_modules(_schemes.__path__):
    importlib.import_module(f"src.Models.DBSchemes.Schemes.{_mod.name}")

from src.Api.utils import PasswordHandler  # noqa: E402
from src.Helpers.config import get_settings  # noqa: E402
from src.Models.DBSchemes.Schemes.academic_term import AcademicTerm  # noqa: E402
from src.Models.DBSchemes.Schemes.associations import (  # noqa: E402
    ClassRoom,
    ClassRoomStudent,
    ParentStudentLink,
)
from src.Models.DBSchemes.Schemes.lesson import Lesson, LessonChunk  # noqa: E402
from src.Models.DBSchemes.Schemes.question_models import Answer, QuestionPractice  # noqa: E402
from src.Models.DBSchemes.Schemes.subject import Subject  # noqa: E402
from src.Models.DBSchemes.Schemes.user_models import Admin, Parent, Student, Teacher  # noqa: E402
from src.Stores.LLM.llm_facatory import LLMProviderFactory  # noqa: E402
from src.Stores.VectorDB.vectordb_factory import VectorDBProviderFactory  # noqa: E402

PASSWORD = "demo1234"


async def main() -> int:
    settings = get_settings()
    dsn = (
        f"postgresql+asyncpg://{settings.POSTGRES_USERNAME}:{settings.POSTGRES_PASSWORD}"
        f"@{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_MAIN_DATABASE}"
    )
    engine = create_async_engine(dsn)
    session_local = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    pw = PasswordHandler.hash_password(PASSWORD)

    async with session_local() as session:
        existing = await session.scalar(select(Admin).where(Admin.email == "admin@demo.learnova"))
        if existing:
            print("Demo data already seeded; nothing to do.")
            return 0

        admin = Admin(
            unique_id="ADMIN001", name="Demo Admin", email="admin@demo.learnova", password_hash=pw
        )
        term = AcademicTerm(
            name="Demo Term",
            start_date=date(2026, 9, 1),
            end_date=date(2027, 6, 30),
            is_active=True,
        )
        biology = Subject(name="Biology (Demo)", description="Demo subject")
        physics = Subject(name="Physics (Demo)", description="Demo subject")
        session.add_all([admin, term, biology, physics])
        await session.flush()

        teachers = []
        for i, subject in enumerate((biology, physics), 1):
            teacher = Teacher(
                unique_id=f"1100{i}",
                name=f"Demo Teacher {i}",
                email=f"teacher{i}@demo.learnova",
                password_hash=pw,
                is_verified=True,
                subject_id=subject.subject_id,
                admin_id=admin.admin_id,
                term_id=term.term_id,
            )
            session.add(teacher)
            teachers.append(teacher)
        await session.flush()

        classrooms = []
        for i, (teacher, subject) in enumerate(zip(teachers, (biology, physics)), 1):
            room = ClassRoom(
                subject_id=subject.subject_id,
                teacher_id=teacher.teacher_id,
                term_id=term.term_id,
                grade_level="Grade 8",
                classroom_name=f"Demo Classroom {i}",
            )
            session.add(room)
            classrooms.append(room)
        await session.flush()

        students = []
        for i in range(1, 6):
            student = Student(
                unique_id=f"2200{i}",
                name=f"Demo Student {i}",
                email=f"student{i}@demo.learnova",
                password_hash=pw,
                is_verified=True,
                admin_id=admin.admin_id,
                term_id=term.term_id,
            )
            session.add(student)
            students.append(student)
        parent = Parent(
            unique_id="P22001",
            name="Demo Parent",
            email="parent@demo.learnova",
            password_hash=pw,
            is_verified=True,
        )
        session.add(parent)
        await session.flush()
        for i, student in enumerate(students):
            session.add(
                ClassRoomStudent(
                    classroom_id=classrooms[i % 2].classroom_id, student_id=student.student_id
                )
            )
        session.add(
            ParentStudentLink(parent_id=parent.parent_id, student_id=students[0].student_id)
        )

        # Lessons: 3 English + 1 Arabic original passages from the eval corpus.
        lesson_specs = [
            (teachers[0], biology, ENGLISH[0]),
            (teachers[0], biology, ENGLISH[1]),
            (teachers[1], physics, ENGLISH[3]),
            (teachers[0], biology, ARABIC[0]),
        ]
        embedder = LLMProviderFactory(config=settings).create(provider=settings.EMBEDDING_BACKEND)
        embedder.set_embedding_model(settings.EMBEDDING_MODEL_ID, settings.EMBEDDING_MODEL_SIZE)
        vectordb = VectorDBProviderFactory(config=settings, db_client=session_local).create(
            provider=settings.VECTOR_DB_BACKEND
        )
        await vectordb.connect()
        await vectordb.create_collection("lesson_vectors", settings.EMBEDDING_MODEL_SIZE)

        for teacher, subject, (title, passage, qa) in lesson_specs:
            lesson = Lesson(
                title=f"{title} (Demo)",
                pdf_url="demo://seeded",
                teacher_id=teacher.teacher_id,
                subject_id=subject.subject_id,
                term_id=term.term_id,
            )
            session.add(lesson)
            await session.flush()
            chunk = LessonChunk(
                lesson_id=lesson.lesson_id,
                chunk_number=1,
                chunk_text=passage,
                chunk_metadata={"page": 1, "lesson_title": lesson.title},
            )
            session.add(chunk)
            await session.flush()
            # vectordb.insert_one uses its own session/connection, so the
            # chunk row must be committed first or its FK check fails.
            await session.commit()
            vector = embedder.embed_text(passage)[0]
            await vectordb.insert_one(
                "lesson_vectors",
                passage,
                vector,
                metadata={"page": 1, "lesson_title": lesson.title},
                record_id=str(chunk.chunk_id),
            )
            for question, answer in qa[:2]:
                practice = QuestionPractice(
                    content=question,
                    difficulty="easy",
                    teacher_id=teacher.teacher_id,
                    term_id=term.term_id,
                )
                session.add(practice)
                await session.flush()
                session.add(
                    Answer(
                        answer_text=answer, is_correct=1, question_practice_id=practice.practice_id
                    )
                )
        await session.commit()
    print(
        "Demo seeded. Logins (password demo1234): admin@demo.learnova, "
        "teacher1@demo.learnova, student1@demo.learnova"
    )
    print(json.dumps({"students": 5, "teachers": 2, "lessons": 4}))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
