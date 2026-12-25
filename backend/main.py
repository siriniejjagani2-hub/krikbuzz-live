
import asyncio
from contextlib import asynccontextmanager

from fastapi import (
    FastAPI,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect
)

from fastapi.middleware.cors import CORSMiddleware

from database import init_db, get_db
from simulator import run_simulator

from auth import router as auth_router
from admin import router as admin_router
from predictions import router as predictions_router
from chat import router as chat_router
from ask import router as ask_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()

    task = asyncio.create_task(run_simulator())

    try:
        yield
    finally:
        task.cancel()

        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Krikbuzz Live API",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
        allow_origins=[
        "http://localhost:3000",
        "https://krikbuzz-live-sandy.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(predictions_router)
app.include_router(chat_router)
app.include_router(ask_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Krikbuzz Live API"
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/matches")
def get_matches():
    conn = get_db()

    try:
        rows = conn.execute(
            "SELECT * FROM matches"
        ).fetchall()

        matches = []

        for row in rows:
            match = dict(row)
            balls = match["legal_balls"]

            match["tournament"] = "International Cricket"

            match["overs"] = (
                f"{balls // 6}.{balls % 6}"
            )

            match["run_rate"] = (
                round(match["runs"] * 6 / balls, 2)
                if balls > 0 else 0.0
            )

            matches.append(match)

        return {"matches": matches}

    finally:
        conn.close()


@app.get("/api/matches/{match_id}/balls")
def get_balls(
    match_id: str,
    since: int = Query(0, ge=0)
):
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
            SELECT * FROM balls
            WHERE match_id = ?
            AND seq > ?
            ORDER BY seq ASC
            """,
            (match_id, since)
        ).fetchall()

        return {
            "balls": [
                {"type": "ball", **dict(row)}
                for row in rows
            ]
        }

    finally:
        conn.close()


def fetch_updates(match_id, since, chat_since):
    conn = get_db()

    try:
        balls = conn.execute(
            """
            SELECT * FROM balls
            WHERE match_id = ?
            AND seq > ?
            ORDER BY seq ASC
            LIMIT 200
            """,
            (match_id, since)
        ).fetchall()

        messages = conn.execute(
            """
            SELECT chat.id, chat.match_id,
                   chat.user_id, users.name,
                   chat.text, chat.created_at
            FROM chat
            JOIN users ON users.id = chat.user_id
            WHERE chat.match_id = ?
            AND chat.id > ?
            ORDER BY chat.id ASC
            LIMIT 200
            """,
            (match_id, chat_since)
        ).fetchall()

        return (
            [dict(row) for row in balls],
            [dict(row) for row in messages]
        )

    finally:
        conn.close()


@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    matchId: str = "demo",
    since: int = 0,
    chatSince: int = 0
):
    await websocket.accept()

    try:
        while True:
            balls, messages = await asyncio.to_thread(
                fetch_updates,
                matchId,
                since,
                chatSince
            )

            for ball in balls:
                await asyncio.wait_for(
                    websocket.send_json({
                        "type": "ball",
                        **ball
                    }),
                    timeout=2
                )

                since = ball["seq"]

            for message in messages:
                await asyncio.wait_for(
                    websocket.send_json({
                        "type": "chat",
                        **message
                    }),
                    timeout=2
                )

                chatSince = message["id"]

            await asyncio.sleep(0.2)

    except (WebSocketDisconnect, TimeoutError, RuntimeError):
        pass

    finally:
        try:
            await websocket.close()
        except Exception:
            pass
