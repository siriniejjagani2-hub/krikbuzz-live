import asyncio
import json
from urllib.request import urlopen
from websockets.asyncio.client import connect

async def receive_ball(ws):
    while True:
        message = json.loads(await ws.recv())
        if message.get("type") == "ball" and "seq" in message:
            return message

async def main():
    with urlopen("http://127.0.0.1:8000/api/matches") as response:
        data = json.load(response)

    match = next(m for m in data["matches"] if m["id"] == "demo")
    seq = match["seq"]

    base = "ws://127.0.0.1:8000/ws?matchId=demo"

    async with connect(f"{base}&since={seq}", proxy=None) as ws:
        ball = await asyncio.wait_for(receive_ball(ws), 15)
        last_seq = ball["seq"]
        print("Last received sequence:", last_seq)

    print("Disconnected for 12 seconds...")
    await asyncio.sleep(12)

    with urlopen("http://127.0.0.1:8000/api/matches") as response:
        data = json.load(response)

    match = next(m for m in data["matches"] if m["id"] == "demo")
    target = match["seq"]

    expected = list(range(last_seq + 1, target + 1))
    received = []

    async with connect(f"{base}&since={last_seq}", proxy=None) as ws:
        for _ in expected:
            ball = await asyncio.wait_for(receive_ball(ws), 15)
            received.append(ball["seq"])

    print("Expected sequences:", expected)
    print("Received sequences:", received)

    if expected and received == expected:
        print("RECONNECTION TEST PASSED")
    else:
        print("RECONNECTION TEST FAILED")

if __name__ == "__main__":
    asyncio.run(main())