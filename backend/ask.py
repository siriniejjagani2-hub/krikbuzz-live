
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from database import get_db
from ai_service import answer_question
from auth import get_current_user

router = APIRouter(
    prefix="/api/matches",
    tags=["Ask AI"]
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


@router.post("/{match_id}/ask")
def ask_match(
    match_id: str,
    data: AskRequest,
    user=Depends(get_current_user)
):
    conn = get_db()

    try:
        match = conn.execute(
            "SELECT * FROM matches WHERE id = ?",
            (match_id,)
        ).fetchone()

        if not match:
            raise HTTPException(
                status_code=404,
                detail="Match not found"
            )

        match_data = dict(match)
        legal_balls = match_data["legal_balls"]

        match_data["overs"] = (
            f"{legal_balls // 6}.{legal_balls % 6}"
        )

        match_data["run_rate"] = (
            round(match_data["runs"] * 6 / legal_balls, 2)
            if legal_balls else 0
        )

        balls = conn.execute(
            """
            SELECT seq, innings, over, ball,
                   runs, wicket, extra_type, commentary
            FROM balls
            WHERE match_id = ?
            ORDER BY seq DESC
            LIMIT 30
            """,
            (match_id,)
        ).fetchall()

        match_data["recent_balls"] = [
            dict(ball) for ball in reversed(balls)
        ]

    finally:
        conn.close()

    try:
        answer = answer_question(
            data.question,
            match_data
        )

        return {"answer": answer}

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="AI temporarily unavailable"
        )
