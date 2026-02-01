"""
Utility functions for error handling and fallback responses.
"""


def create_fallback_intent_response(user_input: str) -> dict:
    """
    Create a fallback response when intent parsing fails.
    
    Args:
        user_input: Original user input
        
    Returns:
        Fallback intent response marking move as invalid
    """
    return {
        "interpreted_move": "invalid",
        "confidence": 0.0,
        "reasoning": "Failed to parse LLM response - treating as invalid move",
        "original_input": user_input
    }


def create_fallback_judge_response() -> dict:
    """
    Create a fallback response when judge parsing fails.
    
    Returns:
        Fallback judge response treating round as draw
    """
    return {
        "player_move_validity": "INVALID",
        "player_validity_reason": "Judge response parsing failed",
        "player_move_valid": False,
        "bot_move_validity": "INVALID",
        "bot_validity_reason": "Judge response parsing failed",
        "bot_move_valid": False,
        "winner": "draw",
        "rule_applied": "System error - round treated as draw",
        "explanation": "Unable to process this round due to a system error. Treating as draw.",
        "state_update": {
            "player_bomb_used": False,
            "bot_bomb_used": False
        },
        "player_bomb_used_this_round": False,
        "bot_bomb_used_this_round": False
    }
