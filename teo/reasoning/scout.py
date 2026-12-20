"""
Scout

Scout presents recommendations produced by the reasoning engine.
"""

from teo.reasoning.engine import get_top_recommendation


def get_daily_recommendation():
    """
    Return today's best recommendation.
    """

    recommendation = get_top_recommendation()

    if recommendation is None:
        return {
            "title": "Scout",

            "message": "No supported Daily Catch confirmed for today (UTC)."
        }

    amount = recommendation["amount"]
    reward = "Chunk" if amount == 1 else "Chunks"
    return {
        "title": recommendation["title"],
        "fish_id": recommendation["knowledge"]["fish_id"],
        "message": (
            f"Trade {recommendation['target']} in {recommendation['location']} "
            f"for {amount} {reward} of Ancient Ambergris. "
            "Manual entry · Check again after game updates."
        ),
        "recommendation": recommendation
    }
