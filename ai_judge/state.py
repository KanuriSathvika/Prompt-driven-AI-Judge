"""
Game State Management Module.
This module handles ONLY state storage - no game logic.
"""

from dataclasses import dataclass


@dataclass
class GameState:
    """
    Represents the current state of the game.
    
    This class only stores state - it does NOT compute winners or apply rules.
    All game logic is handled by the LLM Judge.
    """
    round_number: int = 1
    player_bomb_used: bool = False
    bot_bomb_used: bool = False
    player_score: int = 0
    bot_score: int = 0
    game_over: bool = False
    max_rounds: int = 5  # Default max rounds
    
    def to_dict(self) -> dict:
        """Convert state to dictionary for passing to LLM prompts."""
        return {
            "round_number": self.round_number,
            "player_bomb_used": self.player_bomb_used,
            "bot_bomb_used": self.bot_bomb_used,
            "player_score": self.player_score,
            "bot_score": self.bot_score,
            "game_over": self.game_over,
            "max_rounds": self.max_rounds
        }
    
    def update_from_judge_result(self, judge_result: dict) -> None:
        """
        Update state based on judge's decision.
        
        This method ONLY updates storage based on judge output.
        It does NOT determine winners - that's the LLM's job.
        
        Args:
            judge_result: Dictionary containing judge's decision
        """
        # Update bomb usage based on judge's determination
        if judge_result.get("player_bomb_used_this_round", False):
            self.player_bomb_used = True
        if judge_result.get("bot_bomb_used_this_round", False):
            self.bot_bomb_used = True
        
        # Update scores based on judge's winner determination
        winner = judge_result.get("winner", "draw")
        if winner == "player":
            self.player_score += 1
        elif winner == "bot":
            self.bot_score += 1
        # draw = no score change
        
        # Increment round
        self.round_number += 1
        
        # Check if game should end
        if self.round_number > self.max_rounds:
            self.game_over = True
    
    def reset(self) -> None:
        """Reset game state for a new game."""
        self.round_number = 1
        self.player_bomb_used = False
        self.bot_bomb_used = False
        self.player_score = 0
        self.bot_score = 0
        self.game_over = False
    
    def get_final_result(self) -> str:
        """Get the final game result."""
        if self.player_score > self.bot_score:
            return "PLAYER WINS THE GAME!"
        elif self.bot_score > self.player_score:
            return "BOT WINS THE GAME!"
        else:
            return "GAME ENDS IN A TIE!"


def create_initial_state(max_rounds: int = 5) -> GameState:
    """
    Factory function to create a new game state.
    
    Args:
        max_rounds: Maximum number of rounds to play
        
    Returns:
        A fresh GameState instance
    """
    return GameState(max_rounds=max_rounds)
