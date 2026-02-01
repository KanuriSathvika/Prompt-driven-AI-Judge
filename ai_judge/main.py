"""
Main Game Loop for Rock-Paper-Scissors Plus AI Judge.

This is the entry point that orchestrates:
1. User input collection
2. Move interpretation (Layer 1)
3. Bot move generation
4. Round judging (Layer 2)
5. Response generation (Layer 3)
6. State management
"""

import random
import sys
from typing import Optional

from state import create_initial_state, GameState
from judge import interpret_user_move, judge_round, generate_round_summary_llm
from bot_strategy import choose_bot_move, get_strategy_explanation


# Player move history for strategy analysis
player_move_history: list[str] = []


def display_welcome():
    """Display welcome message and rules."""
    print("""
╔══════════════════════════════════════════════════════════════╗
║           🎮 ROCK-PAPER-SCISSORS PLUS 🎮                     ║
║                   with AI Judge                              ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  RULES:                                                      ║
║  • Rock beats Scissors                                       ║
║  • Scissors beats Paper                                      ║
║  • Paper beats Rock                                          ║
║  • 💣 BOMB beats everything (use only ONCE!)                 ║
║  • Bomb vs Bomb = Draw                                       ║
║                                                              ║
║  MOVES: rock, paper, scissors, bomb                          ║
║  Type 'quit' or 'exit' to end the game                       ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)


def display_game_over(state: GameState):
    """Display final game results."""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                    🏁 GAME OVER 🏁                           ║
╠══════════════════════════════════════════════════════════════╣
""")
    print(f"║  Final Score: Player {state.player_score} - {state.bot_score} Bot")
    print(f"║  {state.get_final_result()}")
    print("""╚══════════════════════════════════════════════════════════════╝
    """)


def play_round(state: GameState, api_key: Optional[str] = None) -> bool:
    """
    Play a single round of the game.
    
    Args:
        state: Current game state
        api_key: Optional API key for LLM
        
    Returns:
        True if game should continue, False to quit
    """
    global player_move_history
    
    print(f"\n🎯 Round {state.round_number} of {state.max_rounds}")
    
    # Show bomb status
    if state.player_bomb_used:
        print("💣 Your bomb has been used")
    else:
        print("💣 You still have your bomb available!")
    
    # Get user input
    print("\nEnter your move (rock/paper/scissors/bomb):")
    user_input = input(">>> ").strip()
    
    # Check for quit commands
    if user_input.lower() in ['quit', 'exit', 'q']:
        print("\n👋 Thanks for playing!")
        return False
    
    # INTELLIGENT BOT STRATEGY: Choose move based on PREVIOUS rounds only
    # Bot makes decision BEFORE seeing player's current move (simultaneous play)
    print("\n🧠 Bot is thinking...")
    bot_move = choose_bot_move(state, player_move_history)
    strategy_reason = get_strategy_explanation(state, player_move_history, bot_move)
    
    # LAYER 1: Interpret user's move (happens simultaneously with bot thinking)
    print("🔍 Interpreting your move...")
    intent_result = interpret_user_move(user_input, api_key)
    
    player_move = intent_result.get("interpreted_move", "invalid")
    confidence = intent_result.get("confidence", 0)
    reasoning = intent_result.get("reasoning", "")
    
    # NOW REVEAL BOTH MOVES (simultaneous reveal)
    print("\n" + "="*50)
    print("🎭 REVEALING MOVES (chosen simultaneously)")
    print("="*50)
    
    # Display player's move with detailed interpretation feedback
    print(f"\n👤 YOU played: {player_move.upper()}")
    print(f"   └─ Input: '{user_input}'")
    
    # Show status based on move type with clear reasons
    if player_move in ["rock", "paper", "scissors", "bomb"]:
        # VALID move
        print("   ✅ Status: VALID MOVE")
        print(f"   📝 Reason: {reasoning}")
        print(f"   🎯 Confidence: {confidence:.0%}")
    elif player_move == "unclear":
        # UNCLEAR move
        print("   ⚠️  Status: UNCLEAR")
        print(f"   📝 Reason: {reasoning}")
        print("   💡 Tip: Be more specific! Say 'rock', 'paper', 'scissors', or 'bomb'")
        print(f"   🎯 Confidence: {confidence:.0%}")
    else:
        # INVALID move
        print("   ❌ Status: INVALID")
        print(f"   📝 Reason: {reasoning}")
        print("   💡 Tip: Valid moves are 'rock', 'paper', 'scissors', or 'bomb'")
        print(f"   🎯 Confidence: {confidence:.0%}")
    
    print(f"\n🤖 BOT played: {bot_move.upper()}")
    print(f"   └─ Strategy: {strategy_reason}")
    
    # Track player move AFTER bot decides (for next round's analysis)
    player_move_history.append(player_move)
    
    # LAYER 2: Judge the round
    print("\n⚖️  AI Judge is evaluating...")
    judge_result = judge_round(state, player_move, bot_move, api_key)
    
    # Capture current round number BEFORE updating state
    current_round = state.round_number
    
    # Combine results for summary (include current round number)
    round_data = {
        **judge_result,
        "player_move": player_move,
        "bot_move": bot_move,
        "current_round": current_round  # Store the actual round number
    }
    
    # Update state based on judge result
    state.update_from_judge_result(judge_result)
    
    # LAYER 3: Generate and display summary using LLM
    print("\n📝 Generating round summary...")
    summary = generate_round_summary_llm(round_data, state, api_key)
    print(summary)
    
    # Check if game is over
    if state.game_over:
        return False
    
    return True


def get_number_of_rounds() -> int:
    """Prompt user for number of rounds to play."""
    while True:
        try:
            user_input = input("\n🎮 How many rounds would you like to play? (1-20): ").strip()
            rounds = int(user_input)
            if 1 <= rounds <= 20:
                return rounds
            else:
                print("⚠️  Please enter a number between 1 and 20.")
        except ValueError:
            print("⚠️  Invalid input. Please enter a number.")


def main(api_key: Optional[str] = None, max_rounds: Optional[int] = None):
    """
    Main game function.
    
    Args:
        api_key: Optional API key (will use GOOGLE_API_KEY env var if not provided)
        max_rounds: Number of rounds to play (if None, will prompt user)
    """
    global player_move_history
    
    # Display welcome
    display_welcome()
    
    # Get number of rounds from user if not provided
    if max_rounds is None:
        max_rounds = get_number_of_rounds()
    
    # Initialize game state and reset player history
    state = create_initial_state(max_rounds=max_rounds)
    player_move_history = []  # Reset history for new game
    
    print(f"\n🎯 Starting a {max_rounds}-round game!")
    print("🧠 Bot is using INTELLIGENT STRATEGY mode!\n")
    
    # Main game loop
    while not state.game_over:
        try:
            should_continue = play_round(state, api_key)
            if not should_continue:
                break
        except KeyboardInterrupt:
            print("\n\n👋 Game interrupted. Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ An error occurred: {e}")
            print("Continuing to next round...")
            state.round_number += 1
            if state.round_number > state.max_rounds:
                state.game_over = True
    
    # Display final results
    display_game_over(state)


if __name__ == "__main__":
    # Parse command line arguments
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Rock-Paper-Scissors Plus with AI Judge"
    )
    parser.add_argument(
        "--api-key",
        type=str,
        help="Google API key (or set GOOGLE_API_KEY env variable)"
    )
    parser.add_argument(
        "--rounds",
        type=int,
        default=None,
        help="Number of rounds to play (if not provided, will prompt user)"
    )
    
    args = parser.parse_args()
    
    main(api_key=args.api_key, max_rounds=args.rounds)
