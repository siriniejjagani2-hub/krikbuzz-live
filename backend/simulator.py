
import random
import asyncio

from database import get_db
from predictions import score_predictions
from commentary import commentary_worker


def generate_ball():
    conn = get_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        match = conn.execute(
            "SELECT * FROM matches WHERE id = ?",
            ("demo",)
        ).fetchone()

        innings = match["innings"]
        runs = match["runs"]
        wickets = match["wickets"]
        legal_balls = match["legal_balls"]
        seq = match["seq"] + 1

        if legal_balls >= 120 or wickets >= 10:
            innings += 1
            runs = 0
            wickets = 0
            legal_balls = 0

        over = legal_balls // 6 + 1
        ball = legal_balls % 6 + 1

        outcome = random.choices(
            [0, 1, 2, 3, 4, 6, "W", "WD", "NB"],
            weights=[25, 30, 12, 3, 15, 8, 5, 1, 1]
        )[0]

        wicket = 0
        extra_type = None
        is_legal = 1
        batter_runs = 0

        if outcome == "W":
            ball_runs = 0
            wicket = 1
            commentary = "Wicket! A batter is dismissed."

        elif outcome == "WD":
            ball_runs = 1
            extra_type = "wide"
            is_legal = 0
            commentary = "Wide ball! One extra run."

        elif outcome == "NB":
            ball_runs = 1
            extra_type = "no_ball"
            is_legal = 0
            commentary = "No ball! One extra run."

        else:
            ball_runs = outcome
            batter_runs = outcome

            if outcome == 6:
                commentary = "SIX! A maximum!"

            elif outcome == 4:
                commentary = "FOUR! A boundary!"

            elif outcome == 0:
                commentary = "Dot ball. No runs scored."

            else:
                commentary = f"{ball_runs} run(s) scored."

        runs += ball_runs
        wickets += wicket
        legal_balls += is_legal

        conn.execute("""
            INSERT INTO balls (
                match_id, seq, innings, over, ball,
                runs, batter_runs, wicket, extra_type,
                is_legal, commentary
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "demo", seq, innings, over, ball,
            ball_runs, batter_runs, wicket, extra_type,
            is_legal, commentary
        ))

        conn.execute("""
            UPDATE matches
            SET innings = ?, runs = ?, wickets = ?,
                legal_balls = ?, seq = ?
            WHERE id = ?
        """, (
            innings, runs, wickets,
            legal_balls, seq, "demo"
        ))

        over_completed = (
            is_legal == 1 and legal_balls % 6 == 0
        )

        innings_completed = (
            legal_balls >= 120 or wickets >= 10
        )

        if over_completed or innings_completed:
            score_predictions(
                conn,
                "demo",
                innings,
                over
            )

        conn.commit()

        return {
            "type": "ball",
            "match_id": "demo",
            "seq": seq,
            "innings": innings,
            "over": over,
            "ball": ball,
            "runs": ball_runs,
            "batter_runs": batter_runs,
            "wicket": wicket,
            "extra_type": extra_type,
            "is_legal": is_legal,
            "total_runs": runs,
            "total_wickets": wickets,
            "overs": f"{legal_balls // 6}.{legal_balls % 6}",
            "run_rate": round(runs * 6 / legal_balls, 2)
            if legal_balls else 0.0,
            "commentary": commentary
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


async def run_simulator():

    queue = asyncio.Queue(maxsize=30)

    worker = asyncio.create_task(
        commentary_worker(queue)
    )

    try:
        while True:

            try:
                ball = await asyncio.to_thread(
                    generate_ball
                )

                print(
                    f"Ball {ball['seq']} | "
                    f"Score: {ball['total_runs']}/"
                    f"{ball['total_wickets']} | "
                    f"Overs: {ball['overs']}"
                )

                try:
                    queue.put_nowait(ball)

                except asyncio.QueueFull:
                    print(
                        "AI queue full. "
                        "Using fallback commentary."
                    )

            except Exception as error:
                print("Simulator error:", error)

            await asyncio.sleep(3)

    finally:
        worker.cancel()

        try:
            await worker

        except asyncio.CancelledError:
            pass
