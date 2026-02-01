"""
Judge Module - Contains the Intent Understanding and Game Logic layers.

This module implements:
1. Intent Understanding Layer - Interprets user moves
2. Game Logic / Judge Layer - Determines round winners

Uses manual JSON parsing with Pydantic validation for reliable outputs.
"""

from typing import Optional
from llm_client import call_llm, call_llm_structured
from prompts import INTENT_PROMPT_TEMPLATE, JUDGE_PROMPT_TEMPLATE, RESPONSE_PROMPT_TEMPLATE
from models import IntentResponse, JudgeResponse
from utils import (
    create_fallback_intent_response,
    create_fallback_judge_response
)
from state import GameState


def interpret_user_move(user_input: str, api_key: Optional[str] = None) -> dict:
    """
    LAYER 1: Intent Understanding Layer
    Interprets a user's free-text input and classifies it into a game move.
    """
    # Handle empty input
    if not user_input or not user_input.strip():
        return {
            "interpreted_move": "invalid",
            "confidence": 1.0,
            "reasoning": "Empty input provided",
            "original_input": user_input
        }
    
    # Build the prompt
    prompt = INTENT_PROMPT_TEMPLATE.format(user_input=user_input.strip())
    
    try:
        # Call LLM with Pydantic validation
        response_model = call_llm_structured(prompt, IntentResponse, api_key)
        
        # Set original input and convert to dict
        response_model.original_input = user_input
        
        return response_model.model_dump()
        
    except Exception as e:
        print(f"[ERROR] Intent interpretation failed: {e}")
        return create_fallback_intent_response(user_input)


def judge_round(
    state: GameState,
    player_move: str,
    bot_move: str,
    api_key: Optional[str] = None
) -> dict:
    """
    LAYER 2: Game Logic / Judge Layer
    Evaluates a round and determines the winner using LLM reasoning.
    """
    # Build the prompt with current state
    prompt = JUDGE_PROMPT_TEMPLATE.format(
        round_number=state.round_number,
        player_bomb_used=str(state.player_bomb_used).lower(),
        bot_bomb_used=str(state.bot_bomb_used).lower(),
        player_score=state.player_score,
        bot_score=state.bot_score,
        player_move=player_move,
        bot_move=bot_move
    )
    
    try:
        # Call LLM with Pydantic validation
        response_model = call_llm_structured(prompt, JudgeResponse, api_key)
        
        # Convert to dict
        response = response_model.model_dump()
        
        # Handle bomb usage - now directly in model (not nested)
        response["player_bomb_used_this_round"] = response.get("player_bomb_used", False)
        response["bot_bomb_used_this_round"] = response.get("bot_bomb_used", False)
        
        # Also handle legacy nested state_update if present
        if response.get("state_update"):
            response["player_bomb_used_this_round"] = response["state_update"].get("player_bomb_used", False)
            response["bot_bomb_used_this_round"] = response["state_update"].get("bot_bomb_used", False)
        
        # Add boolean helper fields
        response["player_move_valid"] = response_model.get_player_move_valid()
        response["bot_move_valid"] = response_model.get_bot_move_valid()
        
        return response
        
    except Exception as e:
        print(f"[ERROR] Judge evaluation failed: {e}")
        return create_fallback_judge_response()


def generate_round_summary(round_data: dict, state: GameState) -> str:
    """
    LAYER 3: Response Generation Layer
    
    Converts judge output into a clean, human-readable summary.
    
    This is a template-based function - no LLM needed here.
    
    Args:
        round_data: Dictionary containing judge results and move info
        state: Current game state (for round number and scores)
        
    Returns:
        Formatted string summary of the round
    """
    # Extract data (use current_round from round_data if available)
    round_num = round_data.get("current_round", state.round_number)
    player_move = round_data.get("player_move", "unknown")
    bot_move = round_data.get("bot_move", "unknown")
    winner = round_data.get("winner", "unknown").lower()
    rule_applied = round_data.get("rule_applied", "")
    explanation = round_data.get("explanation", "")
    
    # Check validity (handle both old and new field names)
    player_valid = round_data.get("player_move_valid", True)
    if isinstance(player_valid, str):
        player_valid = player_valid.upper() == "VALID"
    
    # Build summary
    lines = [
        "",
        "=" * 50,
        f"📍 ROUND {round_num} RESULTS",
        "=" * 50,
        "",
        f"🎮 Player's Move: {_format_move(player_move)}",
        f"🤖 Bot's Move: {_format_move(bot_move)}",
        ""
    ]
    
    # Add validity info if move was invalid
    if not player_valid:
        validity_reason = round_data.get("player_validity_reason", 
                          round_data.get("player_move_validity_reason", ""))
        lines.append(f"⚠️  Player move validity: {validity_reason}")
        lines.append("")
    
    # Add winner announcement
    if winner == "player":
        lines.append("🏆 WINNER: PLAYER! 🎉")
    elif winner == "bot":
        lines.append("🏆 WINNER: BOT 🤖")
    else:
        lines.append("🤝 RESULT: DRAW")
    
    lines.append("")
    
    # Add rule explanation
    if rule_applied:
        lines.append(f"📜 Rule Applied: {rule_applied}")
    if explanation:
        lines.append(f"💬 Explanation: {explanation}")
    
    # Add current score
    lines.extend([
        "",
        "-" * 50,
        f"📊 SCORE: Player {state.player_score} - {state.bot_score} Bot",
        "-" * 50,
        ""
    ])
    
    return "\n".join(lines)


def _format_move(move: str) -> str:
    """Format a move with emoji for display."""
    emoji_map = {
        "rock": "🪨 Rock",
        "paper": "📄 Paper", 
        "scissors": "✂️ Scissors",
        "bomb": "💣 Bomb",
        "unclear": "❓ Unclear",
        "invalid": "❌ Invalid"
    }
    return emoji_map.get(move.lower(), move)


def generate_round_summary_llm(
    round_data: dict,
    state: GameState,
    api_key: Optional[str] = None
) -> str:
    """
    LAYER 3 (LLM Version): Response Generation Layer
    
    Uses LLM to generate a natural language summary of the round.
    
    Args:
        round_data: Dictionary containing judge results and move info
        state: Current game state
        api_key: Optional API key for LLM
        
    Returns:
        LLM-generated summary string
    """
    # Extract data for prompt (use current_round from round_data if available)
    round_number = round_data.get("current_round", state.round_number)
    player_move = round_data.get("player_move", "unknown")
    bot_move = round_data.get("bot_move", "unknown")
    
    # Get move validity
    move_validity = round_data.get("player_move_validity", "VALID")
    if isinstance(round_data.get("player_move_valid"), bool):
        move_validity = "VALID" if round_data["player_move_valid"] else "INVALID"
    
    # Get winner
    winner = round_data.get("winner", "draw").upper()
    if winner == "PLAYER":
        round_winner = "PLAYER WINS"
    elif winner == "BOT":
        round_winner = "BOT WINS"
    else:
        round_winner = "DRAW"
    
    rule_applied = round_data.get("rule_applied", "Standard game rules")
    reason = round_data.get("explanation", round_data.get("player_validity_reason", ""))
    
    # Build the prompt
    prompt = RESPONSE_PROMPT_TEMPLATE.format(
        round_number=round_number,
        player_move=player_move,
        bot_move=bot_move,
        move_validity=move_validity,
        round_winner=round_winner,
        rule_applied=rule_applied,
        reason=reason
    )
    
    try:
        # Call LLM for response
        response_text = call_llm(prompt, api_key)
        
        # Clean up response (remove any extra whitespace)
        summary = response_text.strip()
        
        # Add score footer
        summary += f"\n\n📊 Score: Player {state.player_score} - {state.bot_score} Bot"
        
        return summary
        
    except Exception as e:
        print(f"[WARN] LLM response generation failed: {e}")
        # Fallback to template-based summary
        return generate_round_summary(round_data, state)
