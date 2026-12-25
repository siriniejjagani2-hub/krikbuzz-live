
import asyncio
import time

from groq import RateLimitError
from database import get_db
from ai_service import generate_commentary

cooldown_until = 0


def save_commentary(match_id, seq, commentary):
    conn = get_db()

    try:
        conn.execute(
            """
            UPDATE balls
            SET commentary = ?
            WHERE match_id = ? AND seq = ?
            """,
            (commentary, match_id, seq)
        )

        conn.commit()

    finally:
        conn.close()


async def process_commentary(ball):
    global cooldown_until

    if time.monotonic() < cooldown_until:
        return

    try:
        commentary = await asyncio.to_thread(
            generate_commentary,
            ball
        )

        if commentary:
            await asyncio.to_thread(
                save_commentary,
                ball["match_id"],
                ball["seq"],
                commentary
            )

            print(
                f"AI Commentary #{ball['seq']}: "
                f"{commentary}"
            )

    except RateLimitError as error:
        retry_after = error.response.headers.get(
            "retry-after", "60"
        )

        try:
            delay = max(60, float(retry_after))
        except (ValueError, TypeError):
            delay = 60

        cooldown_until = time.monotonic() + delay

        print(
            f"AI rate limit reached. "
            f"Using fallback for {delay:.0f} seconds."
        )

    except Exception as error:
        print(
            "AI commentary unavailable:",
            type(error).__name__
        )


async def commentary_worker(queue):
    while True:
        ball = await queue.get()

        try:
            await process_commentary(ball)
        finally:
            queue.task_done()
