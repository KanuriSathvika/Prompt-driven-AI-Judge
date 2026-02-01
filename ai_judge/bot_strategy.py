"""
Bot Strategy Module - Intelligent Move Selection for the Bot.

This module implements strategic decision-making for the bot player.
The bot analyzes player behavior on past actions and game state to maximize win probability.

IMPORTANT: This module ONLY selects moves. It does NOT judge winners.
The Judge layer remains separate and neutral.

Uses rule-based strategy:
- Analyzes player patterns (frequencies, streaks, tendencies)
- Counters most common moves
- Strategic bomb deployment at critical moments
- Adds randomness to prevent predictability
"""

import random
from collections import Counter
from state import GameState

# Move counter relationships (what beats what)
COUNTER_MOVES = {
    "rock": "paper",      # Paper beats rock
    "paper": "scissors",  # Scissors beats paper
    "scissors": "rock",   # Rock beats scissors
}

# All valid standard moves
STANDARD_MOVES = ["rock", "paper", "scissors"]

def analyze_player_patterns(player_history: list[str]) -> dict:
    """
    Analyze player's move history to find patterns.
    """
    if not player_history:
        return {
            "move_frequencies": Counter(),
            "most_common": None,
            "last_move": None,
            "streak": 0,
            "tendency": "unknown"
        }
    
    # Filter to valid moves only for analysis
    valid_moves = [m for m in player_history if m in STANDARD_MOVES + ["bomb"]]
    
    if not valid_moves:
        return {
            "move_frequencies": Counter(),
            "most_common": None,
            "last_move": player_history[-1] if player_history else None,
            "streak": 0,
            "tendency": "chaotic"
        }
    
    # Count move frequencies
    frequencies = Counter(valid_moves)
    most_common_move, most_common_count = frequencies.most_common(1)[0]
    
    # Calculate current streak (same move in a row)
    streak = 1
    last_move = valid_moves[-1]
    for i in range(len(valid_moves) - 2, -1, -1):
        if valid_moves[i] == last_move:
            streak += 1
        else:
            break
    
    # Determine tendency
    total_moves = len(valid_moves)
    if most_common_count / total_moves > 0.5:
        tendency = f"favors_{most_common_move}"
    elif len(frequencies) == 1:
        tendency = "repetitive"
    elif streak >= 3:
        tendency = "streaky"
    else:
        tendency = "varied"
    
    return {
        "move_frequencies": frequencies,
        "most_common": most_common_move,
        "last_move": last_move,
        "streak": streak,
        "tendency": tendency
    }


def should_use_bomb_strategically(
    state: GameState,
    player_history: list[str],
    analysis: dict
) -> bool:
    """
    Determine if this is a strategic moment to use the bomb.
    
    Strategic bomb usage conditions:
    1. Bomb hasn't been used yet
    2. Bot is losing and needs a win
    3. It's a critical round (late game)
    4. Player is on a winning streak
    """
    # Can't use bomb if already used
    if state.bot_bomb_used:
        return False
    
    # Calculate game progress (0.0 to 1.0)
    game_progress = state.round_number / state.max_rounds
    
    # Calculate score difference (negative = bot is losing)
    score_diff = state.bot_score - state.player_score
    # Condition 1: Bot is significantly behind in late game
    # If bot is losing by 2+ points after 60% of game, consider bomb
    if game_progress >= 0.6 and score_diff <= -2:
        # High chance to use bomb when desperate
        if random.random() < 0.7:
            return True
    
    # Condition 2: It's the final round and bot is losing
    # Must win to tie or avoid total loss
    if state.round_number == state.max_rounds and score_diff < 0:
        # Very high chance - this is the last chance
        if random.random() < 0.85:
            return True
    
    # Condition 3: Player just used their bomb successfully
    # Counter immediately if bot has bomb available
    if player_history and player_history[-1] == "bomb":
        # Player used bomb, they can't use it again
        # Bot can safely save bomb for later
        return False
    
    # Condition 4: Player is on a 3+ move winning streak
    # Time to disrupt their momentum
    if analysis.get("streak", 0) >= 3:
        if random.random() < 0.4:
            return True
    
    # Condition 5: Random surprise in mid-game (low probability)
    # Keeps bot unpredictable
    if 0.4 <= game_progress <= 0.7:
        if random.random() < 0.08:  # 8% chance
            return True
    
    return False

def choose_counter_move(analysis: dict) -> str:
    """
    Choose a move that counters the predicted player move.   
    Uses pattern analysis to predict what player will play,
    then selects the appropriate counter.
    """
    # If we don't have data, play randomly
    if not analysis.get("most_common"):
        return random.choice(STANDARD_MOVES)
    
    most_common = analysis["most_common"]
    last_move = analysis.get("last_move")
    streak = analysis.get("streak", 0)
    tendency = analysis.get("tendency", "varied")
    # Strategy 1: Counter repetitive players
    # If player plays same move 3+ times, they'll likely continue
    if streak >= 3 and last_move in COUNTER_MOVES:
        predicted_move = last_move
        return COUNTER_MOVES[predicted_move]
    
    # Strategy 2: Counter the most common move
    # If player heavily favors one move, counter it
    if tendency.startswith("favors_") and most_common in COUNTER_MOVES:
        # 70% chance to counter their favorite
        if random.random() < 0.7:
            return COUNTER_MOVES[most_common]
        else:
            # 30% chance to play random
            return random.choice(STANDARD_MOVES)
    
    # Strategy 3: Predict switch after streak
    # Players often switch after playing same move 2 times
    if streak == 2 and last_move in COUNTER_MOVES:
        # Predict they'll switch to counter their own move
        predicted_next = COUNTER_MOVES[last_move]
        if predicted_next in COUNTER_MOVES:
            # Counter their predicted switch
            if random.random() < 0.5:
                return COUNTER_MOVES[predicted_next]
    
    # Strategy 4: Counter the most common move (general)
    # Add probability to avoid being too predictable
    if most_common in COUNTER_MOVES:
        if random.random() < 0.65:  # 65% counter, 35% random
            return COUNTER_MOVES[most_common]
    
    # Fallback: Random move (maintains unpredictability)
    return random.choice(STANDARD_MOVES)


def add_randomness(move: str, probability: float = 0.25) -> str:
    """
    Add randomness to prevent bot from being too predictable.
    Sometimes plays a random move instead of the calculated one. This prevents players from exploiting the bot's patterns.
    """
    if random.random() < probability:
        # Play random to stay unpredictable
        return random.choice(STANDARD_MOVES)
    return move


def choose_bot_move(
    game_state: GameState,
    player_history: list[str],
    use_randomness: bool = True
) -> str:
    """
    Choose the bot's move using intelligent strategy.
    
    This is the main entry point for bot move selection.It combines pattern analysis, strategic bomb usage,
    and counter-move selection.
    """
    # Step 1: Analyze player patterns
    analysis = analyze_player_patterns(player_history)
    
    # Step 2: Check if bomb should be used strategically
    if should_use_bomb_strategically(game_state, player_history, analysis):
        return "bomb"
    
    # Step 3: Choose counter move based on analysis
    move = choose_counter_move(analysis)
    
    # Step 4: Add randomness to prevent exploitation
    if use_randomness:
        move = add_randomness(move, probability=0.25)  # Increased to 25%
    
    return move


def get_strategy_explanation(
    game_state: GameState,
    player_history: list[str],
    chosen_move: str
) -> str:
    """
    Generate a brief explanation of why the bot chose its move.  
    Useful for debugging or showing bot's "thinking" to the player.
    """
    analysis = analyze_player_patterns(player_history)
    
    if chosen_move == "bomb":
        if game_state.round_number == game_state.max_rounds:
            return "🎯 Final round - using bomb for maximum impact!"
        elif game_state.bot_score < game_state.player_score:
            return "🎯 Behind on score - deploying bomb to catch up!"
        else:
            return "🎯 Strategic bomb deployment!"
    
    if not player_history:
        return "🎲 First round - playing randomly"
    
    most_common = analysis.get("most_common")
    streak = analysis.get("streak", 0)
    
    if streak >= 3:
        return f"📊 Detected {streak}-move streak of {analysis.get('last_move')} - countering!"
    elif most_common:
        return f"📊 Player favors {most_common} - countering with {chosen_move}"
    else:
        return "🎲 Mixed strategy to stay unpredictable"
