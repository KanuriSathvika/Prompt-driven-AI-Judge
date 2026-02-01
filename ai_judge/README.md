# 🎮 Rock-Paper-Scissors Plus - AI Judge System

An LLM-powered game judge that uses **prompt-driven logic** to evaluate a Rock-Paper-Scissors game with a special "Bomb" move.

## 🎯 Project Objective

This project demonstrates a **prompt-driven AI architecture** where:
- **Game logic lives in prompts, NOT in hardcoded Python conditionals**
- The LLM acts as a strict, impartial judge
- All rule interpretation and winner determination is done by the AI

## 📁 Project Structure

```
ai_judge/
├── main.py              # Game loop and orchestration
├── state.py             # Game state management (storage only)
├── llm_client.py        # Gemini API wrapper
├── judge.py             # Intent + Judge functions (Layers 1, 2, 3)
├── prompts.py           # All LLM prompts (game logic lives here!)
├── utils.py             # JSON parsing and error handling
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variable template
└── README.md            # This file
```

## 🏗️ Architecture: Three Layers

### Layer 1: Intent Understanding
**File:** `judge.py` → `interpret_user_move()`

- Receives raw user text (e.g., "I'll go with rock!", "rokc", "💣")
- Sends to LLM with classification prompt
- Returns structured JSON with interpreted move and confidence

### Layer 2: Game Logic / Judge
**File:** `judge.py` → `judge_round()`

- Receives interpreted player move, bot move, and game state
- Sends everything to LLM with judging prompt
- LLM applies all game rules and determines winner
- **NO win/lose logic in Python code!**

### Layer 3: Response Generation
**File:** `judge.py` → `generate_round_summary()`

- Converts judge output to human-readable format
- Template-based (no LLM needed)

## 🎲 Game Rules (Defined in Prompts)

1. **Valid moves:** rock, paper, scissors, bomb
2. **Standard RPS:** rock > scissors > paper > rock
3. **Bomb is special:**
   - Beats rock, paper, and scissors
   - Bomb vs bomb = DRAW
   - Each player can use bomb **only ONCE** per game
4. **Invalid/Unclear moves** waste the turn (opponent wins)
5. **Same moves** = DRAW

## 🚀 Setup & Installation

### 1. Install Dependencies
```bash
cd ai_judge
pip install -r requirements.txt
```

### 2. Set Up API Key
Option A: Environment variable
```bash
export GOOGLE_API_KEY=your_api_key_here
```

Option B: Create `.env` file
```bash
cp .env.example .env
# Edit .env and add your key
```

### 3. Run the Game
```bash
python main.py
```

With options:
```bash
python main.py --rounds 3 --api-key YOUR_KEY
```

## 💡 Why This Prompt Structure?

### Intent Prompt Design
- **Clear classification rules** with examples for typos and variations
- **Confidence scoring** to handle ambiguous inputs
- **Strict JSON output** format for reliable parsing

### Judge Prompt Design
- **Complete game state** passed to LLM for context-aware decisions
- **Step-by-step validation** instructions (check validity → check bomb usage → determine winner)
- **Explicit edge cases** (bomb used twice = invalid, bomb vs bomb = draw)
- **Reasoning required** - LLM must explain its decision

## 🔧 Edge Cases Handled

| Scenario | Handling |
|----------|----------|
| Typos ("rokc", "papar") | Interpreted with notes |
| Ambiguous ("rock and paper") | Marked as UNCLEAR |
| Empty input | Marked as INVALID |
| Bomb used twice | INVALID (opponent wins) |
| Bomb vs Bomb | DRAW |
| Gibberish/offensive | INVALID |

## 📈 What I Would Improve Next

1. **Multi-turn memory** - Let LLM remember previous rounds for smarter bot strategy
2. **Prompt caching** - Cache repeated prompt patterns for faster responses
3. **Streaming responses** - Show LLM "thinking" in real-time
4. **Fine-tuned model** - Train a smaller model specifically for this game
5. **Testing suite** - Automated tests for all edge cases
6. **Web UI** - Interactive web interface instead of CLI

## ⚠️ Constraints Followed

- ✅ No hardcoded rock-paper-scissors logic in Python
- ✅ No regex for winner determination
- ✅ LLM explains all decisions
- ✅ All LLM responses are parsed JSON
- ✅ Graceful error handling
- ✅ Prompts are readable and editable
- ✅ Clean, modular code with type hints

## 📝 Example Output

```
🎯 Round 1 of 5
💣 You still have your bomb available!

Enter your move (rock/paper/scissors/bomb):
>>> I think I'll throw a rock

🔍 Interpreting your move...
   Interpreted as: rock (confidence: 95%)
   Reasoning: User mentions "rock" clearly

🤖 Bot chose: scissors

⚖️  AI Judge is evaluating...

==================================================
📍 ROUND 1 RESULTS
==================================================

🎮 Player's Move: 🪨 Rock
🤖 Bot's Move: ✂️ Scissors

🏆 WINNER: PLAYER! 🎉

📜 Rule Applied: Rock beats scissors
💬 Explanation: Rock crushes scissors - standard RPS rule

--------------------------------------------------
📊 SCORE: Player 1 - 0 Bot
--------------------------------------------------
```

## 📄 License

This project is created for the upliance.ai AI Engineer assignment.
