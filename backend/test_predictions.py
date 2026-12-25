import json
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from getpass import getpass

BASE_URL = "http://127.0.0.1:8000"


def api(path, method="GET", data=None, token=None):
    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    body = json.dumps(data).encode() if data else None

    request = Request(
        BASE_URL + path,
        data=body,
        headers=headers,
        method=method
    )

    try:
        with urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read())

    except HTTPError as error:
        return error.code, json.loads(error.read())


print("Starting prediction test...")

password = getpass("Enter fan password: ")

status, result = api(
    "/api/auth/login",
    "POST",
    {
        "email": "fan@example.com",
        "password": password
    }
)

if status != 200:
    print("Login failed:", status, result)
    raise SystemExit

token = result["token"]

print("Login successful!")

while True:
    status, result = api("/api/matches")

    if status != 200:
        print("Unable to fetch match")
        raise SystemExit

    match = next(
        m for m in result["matches"]
        if m["id"] == "demo"
    )

    innings = match["innings"]
    next_over = match["legal_balls"] // 6 + 2

    if next_over > 20 or match["wickets"] >= 10:
        print("Waiting for next innings...")
        time.sleep(3)
        continue

    prediction = {
        "innings": innings,
        "over": next_over,
        "bucket": "6-10"
    }

    print("Current innings:", innings)
    print("Current overs:", match["overs"])
    print("Predicting over:", next_over)

    status, result = api(
        "/api/matches/demo/predictions",
        "POST",
        prediction,
        token
    )

    print("Prediction status:", status)
    print(result)

    if status == 201:
        print("Prediction submitted successfully!")
        break

    if status not in (400, 409):
        raise SystemExit

    time.sleep(3)


status, result = api(
    "/api/matches/demo/predictions",
    "POST",
    prediction,
    token
)

print("\nDuplicate prediction test:", status)
print(result)

print("\nChecking leaderboard...")

status, result = api(
    "/api/matches/demo/leaderboard"
)

print("Leaderboard status:", status)
print(json.dumps(result, indent=4))