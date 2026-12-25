from fastapi import APIRouter, Depends, HTTPException
from auth import require_admin
from simulator import generate_ball

router = APIRouter(
    prefix="/api/matches",
    tags=["Admin"]
)


@router.post("/{match_id}/simulate")
def simulate_match(
    match_id: str,
    user=Depends(require_admin)
):
    if match_id != "demo":
        raise HTTPException(
            status_code=404,
            detail="Match not found"
        )

    ball = generate_ball()

    return {
        "message": "Ball simulated successfully",
        "ball": ball
    }