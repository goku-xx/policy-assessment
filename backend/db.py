import os
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import CheckConstraint as Check, ForeignKey, String, UniqueConstraint, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column as col, relationship, sessionmaker

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/policy"))
Session = sessionmaker(engine)
RATINGS = "('Met','Partly met','Not met')"

class Base(DeclarativeBase):
    pass

class Requirement(Base):
    __tablename__ = "requirements"
    id: Mapped[int] = col(primary_key=True)
    code: Mapped[str] = col(String(1), unique=True)
    name: Mapped[str]
    description: Mapped[str]
    created_at: Mapped[datetime] = col(server_default=func.now())

class Assessment(Base):
    __tablename__ = "assessments"
    id: Mapped[int] = col(primary_key=True)
    filename: Mapped[str]
    file_type: Mapped[str]
    status: Mapped[str]
    created_at: Mapped[datetime] = col(server_default=func.now())
    results: Mapped[list["Result"]] = relationship(order_by="Result.requirement_id")

class Result(Base):
    __tablename__ = "assessment_results"
    id: Mapped[int] = col(primary_key=True)
    assessment_id: Mapped[int] = col(ForeignKey("assessments.id"))
    requirement_id: Mapped[int] = col(ForeignKey("requirements.id"))
    ai_rating: Mapped[str]
    ai_evidence: Mapped[str | None]
    ai_reason: Mapped[str]
    evidence_verified: Mapped[bool | None]
    review_status: Mapped[str] = col(default="pending")
    reviewer_rating: Mapped[str | None]
    reviewer_comment: Mapped[str | None]
    reviewed_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = col(server_default=func.now())
    requirement: Mapped[Requirement] = relationship()
    __table_args__ = (
        UniqueConstraint("assessment_id", "requirement_id"),
        Check(f"ai_rating IN {RATINGS}"),
        Check(f"reviewer_rating IN {RATINGS}"),
        Check("review_status IN ('pending','accepted','overridden')"),
    )
