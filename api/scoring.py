from twenty.rules import MAX_QUESTIONS

WIN_BASE = 100
PER_UNUSED_TURN = 5
HINT_PENALTY = 20


def score_for(status: str, used: int, hinted: bool) -> int:
    """won: 100 + (20 - used) * 5 - (20 if hinted); lost: 0.

    `used` is the final view's count (asks, guesses and the hint all count).
    """
    if status != "won":
        return 0
    return WIN_BASE + (MAX_QUESTIONS - used) * PER_UNUSED_TURN - (HINT_PENALTY if hinted else 0)
