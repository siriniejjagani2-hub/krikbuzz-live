
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from auth import get_current_user
from database import get_db
from ai_service import moderate_chat

router = APIRouter(
    prefix="/api/matches",
    tags=["Live Chat"]
)


class ChatRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)


def check_chat(conn, match_id, user_id):
    match = conn.execute(
        "SELECT id FROM matches WHERE id = ?",
        (match_id,)
    ).fetchone()

    if not match:
        raise HTTPException(
            status_code=404,
            detail="Match not found"
        )

    recent = conn.execute(
        """
        SELECT COUNT(*) AS total
        FROM chat
        WHERE user_id = ?
        AND created_at > datetime('now', '-10 seconds')
        """,
        (user_id,)
    ).fetchone()

    if recent["total"] >= 5:
        raise HTTPException(
            status_code=429,
            detail="Maximum 5 messages per 10 seconds"
        )


@router.post("/{match_id}/chat", status_code=201)
def send_message(
    match_id: str,
    data: ChatRequest,
    user=Depends(get_current_user)
):
    text = data.text.strip()

    if not text:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty"
        )

    conn = get_db()

    try:
        check_chat(conn, match_id, user["id"])
    finally:
        conn.close()

    try:
        allowed = moderate_chat(text)
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="AI moderation temporarily unavailable"
        )

    if not allowed:
        raise HTTPException(
            status_code=422,
            detail="Message blocked by AI moderation"
        )

    conn = get_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        check_chat(conn, match_id, user["id"])

        cursor = conn.execute(
            """
            INSERT INTO chat (user_id, match_id, text)
            VALUES (?, ?, ?)
            """,
            (user["id"], match_id, text)
        )

        message = conn.execute(
            """
            SELECT chat.id, chat.match_id,
                   chat.user_id, users.name,
                   chat.text, chat.created_at
            FROM chat
            JOIN users ON users.id = chat.user_id
            WHERE chat.id = ?
            """,
            (cursor.lastrowid,)
        ).fetchone()

        conn.commit()

        return {
            "type": "chat",
            **dict(message)
        }

    finally:
        conn.close()


@router.get("/{match_id}/chat")
def get_chat(match_id: str):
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
            SELECT chat.id, chat.match_id,
                   chat.user_id, users.name,
                   chat.text, chat.created_at
            FROM chat
            JOIN users ON users.id = chat.user_id
            WHERE chat.match_id = ?
            ORDER BY chat.id DESC
            LIMIT 50
            """,
            (match_id,)
        ).fetchall()

        return {
            "messages": [
                dict(row) for row in reversed(rows)
            ]
        }

    finally:
        conn.close()
