"""
Pydantic Models for structured LLM responses.

These models are used for VALIDATION ONLY (not for Gemini schema).
Gemini's structured output has limited support, so we use manual JSON parsing
with Pydantic validation.
"""

from pydantic import BaseModel, field_validator
from typing import Literal, Optional, Dict, Any


class IntentResponse(BaseModel):
    """Model for intent understanding response."""
    
    interpreted_move: str
    confidence: float
    reasoning: str
    original_input: Optional[str] = None
    
    @field_validator('interpreted_move')
    @classmethod
    def validate_move(cls, v: str) -> str:
        """Normalize and validate move."""
        v = v.lower().strip()
        valid = ["rock", "paper", "scissors", "bomb", "unclear", "invalid"]
        return v if v in valid else "invalid"
    
    @field_validator('confidence')
    @classmethod
    def validate_confidence(cls, v: float) -> float:
        """Ensure confidence is between 0 and 1."""
        return max(0.0, min(1.0, float(v)))


class JudgeResponse(BaseModel):
    """Model for judge round evaluation response."""
    
    player_move_validity: str
    player_validity_reason: str
    bot_move_validity: str
    bot_validity_reason: str
    winner: str
    rule_applied: str
    explanation: str
    player_bomb_used: bool = False
    bot_bomb_used: bool = False
    # Legacy support for nested state_update
    state_update: Optional[Dict[str, Any]] = None
    
    @field_validator('player_move_validity', 'bot_move_validity')
    @classmethod
    def validate_validity(cls, v: str) -> str:
        """Normalize validity."""
        v = v.upper().strip()
        return v if v in ["VALID", "INVALID", "UNCLEAR"] else "VALID"
    
    @field_validator('winner')
    @classmethod
    def normalize_winner(cls, v: str) -> str:
        """Normalize winner to lowercase."""
        v = v.lower().strip()
        if v == "none":
            return "draw"
        return v if v in ["player", "bot", "draw"] else "draw"
    
    def model_post_init(self, __context) -> None:
        """Handle nested state_update after initialization."""
        if self.state_update:
            self.player_bomb_used = self.state_update.get("player_bomb_used", False)
            self.bot_bomb_used = self.state_update.get("bot_bomb_used", False)
    
    def get_player_move_valid(self) -> bool:
        """Helper to check if player move is valid."""
        return self.player_move_validity.upper() == "VALID"
    
    def get_bot_move_valid(self) -> bool:
        """Helper to check if bot move is valid."""
        return self.bot_move_validity.upper() == "VALID"
