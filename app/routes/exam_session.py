from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_candidate_id
from app.database.database import get_db
from app.models.exam_session import ExamSession
from app.schemas.exam_session import SessionResponse, SessionSubmit
from app.services.exam_grading import AI_DEMO_ANSWER_KEY, grade_ai_demo_answers

router = APIRouter(
    prefix="/sessions",
    tags=["Exam Sessions"]
)


def _get_candidate_session(
    session_id: int,
    candidate_id: int,
    db: Session,
) -> ExamSession:
    session = db.query(ExamSession).filter(
        ExamSession.id == session_id,
        ExamSession.candidate_id == candidate_id,
    ).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


# 1. Start Exam Session
@router.post("/start", response_model=SessionResponse)
def start_session(
    db: Session = Depends(get_db),
    current_candidate_id: int = Depends(get_current_candidate_id),
):
    # Prevent starting multiple simultaneous active sessions
    active_session = db.query(ExamSession).filter(
        ExamSession.candidate_id == current_candidate_id,
        ExamSession.status.in_(["IN_PROGRESS", "PAUSED"])
    ).first()
    if active_session:
        raise HTTPException(
            status_code=400,
            detail=f"Candidate already has an active session (Session ID: {active_session.id}, Status: {active_session.status})"
        )

    # Create new session
    new_session = ExamSession(
        candidate_id=current_candidate_id,
        status="IN_PROGRESS",
        start_time=datetime.now(timezone.utc)
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)

    return new_session


# 2. Submit Exam Session
@router.post("/{session_id}/submit", response_model=SessionResponse)
def submit_session(
    session_id: int,
    submission: SessionSubmit,
    db: Session = Depends(get_db),
    current_candidate_id: int = Depends(get_current_candidate_id),
):
    session = _get_candidate_session(session_id, current_candidate_id, db)

    if session.status == "SUBMITTED":
        raise HTTPException(status_code=400, detail="Session is already submitted.")
    if session.status == "DISQUALIFIED":
        raise HTTPException(
            status_code=400,
            detail="A disqualified session cannot be submitted.",
        )
    exam_score = None
    if submission.answers is None:
        if session.status == "IN_PROGRESS":
            raise HTTPException(
                status_code=422,
                detail="Answers are required to submit an in-progress exam.",
            )
    else:
        try:
            exam_score = grade_ai_demo_answers(submission.answers)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    session.status = "SUBMITTED"
    session.end_time = datetime.now(timezone.utc)
    session.exam_score = exam_score
    session.exam_score_total = (
        len(AI_DEMO_ANSWER_KEY) if exam_score is not None else None
    )
    db.commit()
    db.refresh(session)
    return session


# 3. Get Session Details
@router.get("/{session_id}", response_model=SessionResponse)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_candidate_id: int = Depends(get_current_candidate_id),
):
    return _get_candidate_session(session_id, current_candidate_id, db)