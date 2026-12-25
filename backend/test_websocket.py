import asyncio
import json
import time
from urllib.request import urlopen
from websockets.asyncio.client import connect

CLIENTS = 50

async def main():
    with urlopen("http://127.0.0.1:8000/api/matches") as response:
        data = json.load(response)

    match = next(m for m in data["matches"] if m["id"] == "demo")
    seq = match["seq"]

    url = f"ws://127.0.0.1:8000/ws?matchId=demo&since={seq}"

    sockets = []

    async def receive(ws):
        while True:
            message = json.loads(await ws.recv())

            if message.get("type") == "ball" and "seq" in message:
                return message["seq"], time.perf_counter()

    try:
        sockets = await asyncio.gather(
            *[connect(url, proxy=None) for _ in range(CLIENTS)]
        )

        print(f"Connected clients: {len(sockets)}")

        results = await asyncio.wait_for(
            asyncio.gather(*[receive(ws) for ws in sockets]),
            timeout=20
        )

        sequences = {result[0] for result in results}
        times = [result[1] for result in results]
        spread = max(times) - min(times)

        print(f"Clients received updates: {len(results)}")
        print(f"Ball sequences: {sequences}")
        print(f"Delivery spread: {spread:.4f} seconds")

        if len(sequences) == 1 and spread <= 1:
            print("TEST PASSED")
        else:
            print("TEST FAILED")

    finally:
        await asyncio.gather(
            *[ws.close() for ws in sockets]
        )

if __name__ == "__main__":
    asyncio.run(main())