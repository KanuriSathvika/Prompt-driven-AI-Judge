"""
Streamlit UI for Rock-Paper-Scissors Plus AI Judge.
"""

import os
from typing import Optional
import streamlit as st
from dotenv import load_dotenv

from state import create_initial_state, GameState
from judge import interpret_user_move, judge_round, generate_round_summary_llm
from bot_strategy import choose_bot_move, get_strategy_explanation

# Load environment variables from .env file
# Try current directory first, then parent directory
load_dotenv()  # Current directory
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))  # Parent directory

# Get API key from environment
API_KEY = os.getenv("GOOGLE_API_KEY")


def initialize_session_state():
    """Initialize all session state variables."""
    if 'game_state' not in st.session_state:
        st.session_state.game_state = None
    if 'player_move_history' not in st.session_state:
        st.session_state.player_move_history = []
    if 'game_started' not in st.session_state:
        st.session_state.game_started = False
    if 'round_results' not in st.session_state:
        st.session_state.round_results = []
    if 'processing' not in st.session_state:
        st.session_state.processing = False
    if 'last_round_data' not in st.session_state:
        st.session_state.last_round_data = None


def reset_game():
    """Reset the game to initial state."""
    st.session_state.game_state = None
    st.session_state.player_move_history = []
    st.session_state.game_started = False
    st.session_state.round_results = []
    st.session_state.processing = False
    st.session_state.last_round_data = None


def start_new_game(max_rounds: int):
    """Start a new game with specified rounds."""
    st.session_state.game_state = create_initial_state(max_rounds=max_rounds)
    st.session_state.player_move_history = []
    st.session_state.game_started = True
    st.session_state.round_results = []
    st.session_state.processing = False
    st.session_state.last_round_data = None


def format_move_emoji(move: str) -> str:
    """Format a move with emoji."""
    emoji_map = {
        "rock": "🪨 Rock",
        "paper": "📄 Paper",
        "scissors": "✂️ Scissors",
        "bomb": "💣 Bomb",
        "unclear": "❓ Unclear",
        "invalid": "❌ Invalid"
    }
    return emoji_map.get(move.lower(), move)


def play_round(user_move: str, api_key: Optional[str] = None):
    """Play a single round of the game."""
    state = st.session_state.game_state
    
    # INTELLIGENT BOT STRATEGY: Choose move based on PREVIOUS rounds only
    # Bot decides BEFORE seeing player's current move (simultaneous play)
    bot_move = choose_bot_move(state, st.session_state.player_move_history)
    strategy_reason = get_strategy_explanation(state, st.session_state.player_move_history, bot_move)
    
    # LAYER 1: Interpret user's move (happens simultaneously with bot thinking)
    intent_result = interpret_user_move(user_move, api_key)
    player_move = intent_result.get("interpreted_move", "invalid")
    confidence = intent_result.get("confidence", 0)
    reasoning = intent_result.get("reasoning", "")
    
    # Track player move AFTER bot decides (for next round's analysis)
    st.session_state.player_move_history.append(player_move)
    
    # LAYER 2: Judge the round
    judge_result = judge_round(state, player_move, bot_move, api_key)
    
    # Capture current round number BEFORE updating state
    current_round = state.round_number
    
    # Combine results for summary
    round_data = {
        **judge_result,
        "player_move": player_move,
        "bot_move": bot_move,
        "current_round": current_round,
        "intent_confidence": confidence,
        "intent_reasoning": reasoning,
        "strategy_reason": strategy_reason,
        "user_input": user_move
    }
    
    # Update state based on judge result
    state.update_from_judge_result(judge_result)
    
    # LAYER 3: Generate summary using LLM
    summary = generate_round_summary_llm(round_data, state, api_key)
    round_data["summary"] = summary
    
    # Store round result
    st.session_state.round_results.append(round_data)
    st.session_state.last_round_data = round_data
    
    return round_data


def display_rules():
    """Display game rules in a nice format."""
    st.markdown("""
    ### 📜 Game Rules
    
    | Move | Beats |
    |------|-------|
    | 🪨 Rock | ✂️ Scissors |
    | ✂️ Scissors | 📄 Paper |
    | 📄 Paper | 🪨 Rock |
    | 💣 Bomb | Everything! (use only ONCE) |
    
    - **Same moves** = Draw
    - **Bomb vs Bomb** = Draw
    - **Invalid/Unclear moves** = Opponent wins
    """)


def display_scoreboard(state: GameState):
    """Display the current scoreboard."""
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("👤 Player", state.player_score)
    with col2:
        st.metric("🎯 Round", f"{state.round_number} / {state.max_rounds}")
    with col3:
        st.metric("🤖 Bot", state.bot_score)


def display_bomb_status(state: GameState):
    """Display bomb availability status."""
    col1, col2 = st.columns(2)
    
    with col1:
        if state.player_bomb_used:
            st.warning("💣 Your bomb: **USED**")
        else:
            st.success("💣 Your bomb: **AVAILABLE**")
    
    with col2:
        if state.bot_bomb_used:
            st.info("🤖 Bot's bomb: **USED**")
        else:
            st.info("🤖 Bot's bomb: **AVAILABLE**")


def display_round_result(round_data: dict):
    """Display the result of a round."""
    winner = round_data.get("winner", "draw").lower()
    player_move = round_data.get('player_move', 'unknown')
    confidence = round_data.get('intent_confidence', 1.0)
    reasoning = round_data.get('intent_reasoning', '')
    
    # Emphasize simultaneous play
    st.markdown("### 🎭 Both players chose simultaneously:")
    
    # Moves display
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**Your Move:** {format_move_emoji(player_move)}")
        st.caption(f"Input: \"{round_data.get('user_input', '')}\"")
        
        # Show interpretation status with clear reasons
        if player_move in ["rock", "paper", "scissors", "bomb"]:
            st.success("✅ **VALID MOVE**")
            if reasoning:
                st.caption(f"📝 {reasoning}")
            st.caption(f"🎯 Confidence: {confidence:.0%}")
        elif player_move == "unclear":
            st.warning("⚠️ **UNCLEAR**")
            if reasoning:
                st.caption(f"📝 {reasoning}")
            st.caption("💡 Tip: Be more specific! Say 'rock', 'paper', 'scissors', or 'bomb'")
        else:
            st.error("❌ **INVALID**")
            if reasoning:
                st.caption(f"📝 {reasoning}")
            st.caption("💡 Tip: Valid moves are 'rock', 'paper', 'scissors', or 'bomb'")
    
    with col2:
        st.markdown(f"**Bot's Move:** {format_move_emoji(round_data.get('bot_move', 'unknown'))}")
        st.caption(round_data.get('strategy_reason', ''))
    
    # Winner announcement
    st.markdown("---")
    if winner == "player":
        st.success("## 🏆 You Win This Round!")
    elif winner == "bot":
        st.error("## 🤖 Bot Wins This Round!")
    else:
        st.info("## 🤝 It's a Draw!")
    
    # Rule explanation
    with st.expander("📋 Detailed Explanation"):
        st.markdown(f"**Rule Applied:** {round_data.get('rule_applied', 'N/A')}")
        st.markdown(f"**Explanation:** {round_data.get('explanation', 'N/A')}")


def display_game_history():
    """Display the history of all rounds played."""
    if not st.session_state.round_results:
        return
    
    st.markdown("### 📜 Game History")
    
    for i, round_data in enumerate(st.session_state.round_results, 1):
        winner = round_data.get("winner", "draw").lower()
        winner_emoji_map = {"player": "🏆", "bot": "🤖"}
        winner_emoji = winner_emoji_map.get(winner, "🤝")
        
        with st.expander(f"Round {i}: {winner_emoji} {format_move_emoji(round_data.get('player_move', ''))} vs {format_move_emoji(round_data.get('bot_move', ''))}"):
            st.markdown(f"**Your Move:** {format_move_emoji(round_data.get('player_move', 'unknown'))}")
            st.markdown(f"**Bot's Move:** {format_move_emoji(round_data.get('bot_move', 'unknown'))}")
            st.markdown(f"**Result:** {winner.upper()}")
            st.markdown(f"**Rule:** {round_data.get('rule_applied', 'N/A')}")


def display_final_results(state: GameState):
    """Display final game results."""
    st.markdown("---")
    st.markdown("# 🏁 Game Over!")
    
    if state.player_score > state.bot_score:
        st.balloons()
        st.success("## 🎉 Congratulations! You Won!")
        st.markdown(f"### Final Score: **{state.player_score}** - {state.bot_score}")
    elif state.bot_score > state.player_score:
        st.error("## 🤖 Bot Wins!")
        st.markdown(f"### Final Score: {state.player_score} - **{state.bot_score}**")
    else:
        st.info("## 🤝 It's a Tie!")
        st.markdown(f"### Final Score: {state.player_score} - {state.bot_score}")
    
    # Show summary
    total_rounds = len(st.session_state.round_results)
    player_wins = sum(1 for r in st.session_state.round_results if r.get("winner", "").lower() == "player")
    bot_wins = sum(1 for r in st.session_state.round_results if r.get("winner", "").lower() == "bot")
    draws = total_rounds - player_wins - bot_wins
    
    st.markdown(f"""
    ### 📊 Game Summary
    - **Total Rounds:** {total_rounds}
    - **Your Wins:** {player_wins}
    - **Bot Wins:** {bot_wins}
    - **Draws:** {draws}
    """)


def main():
    """Main Streamlit application."""
    st.set_page_config(
        page_title="Rock-Paper-Scissors AI Judge",
        page_icon="🎮",
        layout="centered"
    )
    
    # Initialize session state
    initialize_session_state()
    
    # Title
    st.title("🎮 Rock-Paper-Scissors Plus")
    st.markdown("### with AI Judge 🤖⚖️")
    
    # Sidebar for settings
    with st.sidebar:
        st.header("⚙️ Settings")
        
        # Show API key status
        if API_KEY:
            st.success("✅ API Key loaded from .env")
        else:
            st.error("❌ API Key not found! Add GOOGLE_API_KEY to .env file")
        
        st.markdown("---")
        
        # Game controls
        if not st.session_state.game_started:
            max_rounds = st.slider("Number of Rounds", min_value=1, max_value=10, value=5)
            if st.button("🎮 Start New Game", type="primary", use_container_width=True):
                start_new_game(max_rounds)
                st.rerun()
        else:
            if st.button("🔄 Restart Game", type="secondary", use_container_width=True):
                reset_game()
                st.rerun()
        
        st.markdown("---")
        display_rules()
    
    # Main game area
    if not st.session_state.game_started:
        # Welcome screen
        st.markdown("""
        ## 👋 Welcome!
        
        This is **Rock-Paper-Scissors Plus** with an AI-powered judge!
        
        ### Features:
        - 🧠 **AI Intent Understanding** - Type naturally (or use buttons)
        - ⚖️ **AI Judge** - Fair and impartial round decisions
        - 🤖 **Smart Bot** - Adaptive strategy that learns your patterns
        - 💣 **Bomb Move** - A special one-time-use move that beats everything!
        
        ### How to Play:
        1. Set the number of rounds in the sidebar
        2. Click "Start New Game"
        3. Choose your move each round!
        
        ---
        *Set the number of rounds in the sidebar, then start the game!*
        """)
        
    elif st.session_state.game_state.game_over:
        # Game over screen
        display_final_results(st.session_state.game_state)
        display_game_history()
        
        st.markdown("---")
        if st.button("🎮 Play Again", type="primary", use_container_width=True):
            reset_game()
            st.rerun()
            
    else:
        # Active game
        state = st.session_state.game_state
        
        # Scoreboard
        display_scoreboard(state)
        st.markdown("---")
        
        # Bomb status
        display_bomb_status(state)
        st.markdown("---")
        
        # Show last round result
        if st.session_state.last_round_data:
            display_round_result(st.session_state.last_round_data)
            st.markdown("---")
        
        # Move selection
        st.markdown(f"### 🎯 Round {state.round_number}")
        st.markdown("**Choose your move:**")
        
        # Quick move buttons
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if st.button("🪨 Rock", use_container_width=True, key="btn_rock"):
                play_round("rock", API_KEY)
                st.rerun()
        
        with col2:
            if st.button("📄 Paper", use_container_width=True, key="btn_paper"):
                play_round("paper", API_KEY)
                st.rerun()
        
        with col3:
            if st.button("✂️ Scissors", use_container_width=True, key="btn_scissors"):
                play_round("scissors", API_KEY)
                st.rerun()
        
        with col4:
            bomb_disabled = state.player_bomb_used
            if st.button("💣 Bomb", use_container_width=True, key="btn_bomb", disabled=bomb_disabled):
                play_round("bomb", API_KEY)
                st.rerun()
        
        # Or type custom input
        st.markdown("**Or type your move:**")
        with st.form("custom_move_form", clear_on_submit=True):
            custom_move = st.text_input(
                "Enter move",
                placeholder="Type 'rock', 'paper', 'scissors', 'bomb' or get creative!",
                label_visibility="collapsed"
            )
            submitted = st.form_submit_button("🎯 Play", type="primary", use_container_width=True)
            
            if submitted and custom_move:
                play_round(custom_move, API_KEY)
                st.rerun()
        
        # Game history at the bottom
        if st.session_state.round_results:
            st.markdown("---")
            display_game_history()


if __name__ == "__main__":
    main()
