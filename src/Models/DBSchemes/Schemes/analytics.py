import uuid

from sqlalchemy import Column, Date, Index, Text
from sqlalchemy.dialects.postgresql import UUID

from .base import BaseModel


class AnalyticsReport(BaseModel):
    __tablename__ = "analytics_reports"

    report_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        unique=True,
        nullable=False,
    )
    content = Column(Text, nullable=False)
    report_date = Column(Date, nullable=False)

    student_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    teacher_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    week_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    term_id = Column(UUID(as_uuid=True), nullable=False, index=True)

    # Relationships - temporarily commented out due to missing foreign keys
    # student = relationship("Student", back_populates="analytics_reports", lazy="select")
    # teacher = relationship("Teacher", back_populates="analytics_reports", lazy="select")
    # week = relationship("TermWeek", back_populates="analytics_reports", lazy="select")
    # term = relationship("AcademicTerm", back_populates="analytics_reports", lazy="select")

    __table_args__ = (
        Index("ix_analytics_student_report_date", student_id, report_date),
        Index("ix_analytics_teacher_report_date", teacher_id, report_date),
        Index("ix_analytics_report_date", report_date),
    )

    def __repr__(self):
        return f"<AnalyticsReport(report_date={self.report_date}, term_id={self.term_id})>"


# alembic alembic revision --autogenerate -m "Add foreign key constraints to analytics report"
