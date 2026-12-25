import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from auth import get_current_user
from database import get_db

router = APIRouter(
    prefix="/api/matches",
    tags=["Predictions"]
)


class PredictionRequest(BaseModel):
    innings: int = Field(ge=1)
    over: int = Field(ge=1, le=20)
    bucket: Literal["0-5", "6-10", "11+"]


@router.post("/{match_id}/predictions", status_code=201)
def create_prediction(
    match_id: str,
    data: PredictionRequest,
    user=Depends(get_current_user)
):
    if user["role"] != "fan":
        raise HTTPException(
            status_code=403,
            detail="Only fans can submit predictions"
        )

    conn = get_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        match = conn.execute(
            "SELECT * FROM matches WHERE id = ?",
            (match_id,)
        ).fetchone()

        if not match:
            raise HTTPException(
                status_code=404,
                detail="Match not found"
            )

        current_over = match["legal_balls"] // 6 + 1

        if data.innings != match["innings"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid innings"
            )

        if data.over < current_over:
            raise HTTPException(
                status_code=409,
                detail="Prediction window closed"
            )

        started = conn.execute(
            """
            SELECT id FROM balls
            WHERE match_id = ?
            AND innings = ?
            AND over = ?
            LIMIT 1
            """,
            (match_id, data.innings, data.over)
        ).fetchone()

        if started:
            raise HTTPException(
                status_code=409,
                detail="Over already started"
            )

        if data.over > current_over + 1:
            raise HTTPException(
                status_code=400,
                detail="Predict only the upcoming over"
            )

        cursor = conn.execute(
            """
            INSERT INTO predictions
            (user_id, match_id, innings, over, bucket)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user["id"],
                match_id,
                data.innings,
                data.over,
                data.bucket
            )
        )

        conn.commit()

        return {
            "message": "Prediction submitted successfully",
            "prediction_id": cursor.lastrowid,
            "innings": data.innings,
            "over": data.over,
            "bucket": data.bucket,
            "points": 0
        }

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="You already predicted this over"
        )

    finally:
        conn.close()


@router.get("/{match_id}/leaderboard")
def get_leaderboard(match_id: str):
    conn = get_db()

    try:
        match = conn.execute(
            "SELECT id FROM matches WHERE id = ?",
            (match_id,)
        ).fetchone()

        if not match:
            raise HTTPException(
                status_code=404,
                detail="Match not found"
            )

        rows = conn.execute(
            """
            SELECT
                users.id AS user_id,
                users.name,
                SUM(predictions.points) AS points,
                COUNT(predictions.id) AS predictions
            FROM predictions
            JOIN users
                ON users.id = predictions.user_id
            WHERE predictions.match_id = ?
            GROUP BY users.id, users.name
            ORDER BY points DESC, users.id ASC
            """,
            (match_id,)
        ).fetchall()

        leaderboard = []

        for rank, row in enumerate(rows, start=1):
            leaderboard.append({
                "rank": rank,
                **dict(row)
            })

        return {"leaderboard": leaderboard}

    finally:
        conn.close()


def score_predictions(conn, match_id, innings, over):
    result = conn.execute(
        """
        SELECT COALESCE(SUM(runs), 0) AS total
        FROM balls
        WHERE match_id = ?
        AND innings = ?
        AND over = ?
        """,
        (match_id, innings, over)
    ).fetchone()

    total = result["total"]

    if total <= 5:
        actual_bucket = "0-5"
    elif total <= 10:
        actual_bucket = "6-10"
    else:
        actual_bucket = "11+"

    buckets = ["0-5", "6-10", "11+"]

    predictions = conn.execute(
        """
        SELECT id, bucket FROM predictions
        WHERE match_id = ?
        AND innings = ?
        AND over = ?
        AND scored = 0
        """,
        (match_id, innings, over)
    ).fetchall()

    for prediction in predictions:
        difference = abs(
            buckets.index(prediction["bucket"])
            - buckets.index(actual_bucket)
        )

        if difference == 0:
            points = 10
        elif difference == 1:
            points = 3
        else:
            points = 0

        conn.execute(
            """
            UPDATE predictions
            SET points = ?, scored = 1
            WHERE id = ?
            """,
            (points, prediction["id"])
        )