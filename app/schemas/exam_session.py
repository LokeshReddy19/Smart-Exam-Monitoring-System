from datetime import datetime
from pydantic import BaseModel, Field, StrictInt


class SessionSubmit(BaseModel):
    answers: list[StrictInt] | None = Field(default=None, min_length=5, max_length=5)


class SessionResponse(BaseModel):
    id: int
    candidate_id: int
    status: str
    start_time: datetime | None = None
    end_time: datetime | None = None
    exam_score: int | None = None
    exam_score_total: int | None = None

    class Config:
        from_attributes = True