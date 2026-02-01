# 🎮 Rock-Paper-Scissors Plus - AI Judge System

An LLM-powered game judge for Rock-Paper-Scissors with a special "Bomb" move. This project demonstrates **prompt-driven AI architecture** where game logic lives entirely in natural language prompts, not hardcoded conditionals.

---

## 📦 Deliverables

### ✅ 1. Prompts Designed

All prompts are located in [`ai_judge/prompts.py`](ai_judge/prompts.py):

#### **System Prompt**
```
You are a strict, impartial judge for a game called "Rock-Paper-Scissors Plus".

GAME RULES:
1. Valid moves are: rock, paper, scissors, bomb
2. Standard rules: rock beats scissors, scissors beats paper, paper beats rock
3. BOMB is a special move:
   - Bomb beats rock, paper, and scissors
   - Bomb vs bomb = DRAW
   - Each player can only use bomb ONCE per game
   - Using bomb a second time is INVALID
4. Same moves (rock vs rock, etc.) = DRAW
5. If a move is unclear or ambiguous = mark as UNCLEAR
6. Invalid or unclear moves waste the turn (opponent wins by default)
```

#### **Intent Interpretation Prompt**
Classifies raw user input (typos, emojis, slang) into structured moves:
- Handles synonyms: "stone" → rock, "fist" → rock
- Handles typos: "rokc" → rock, "papar" → paper
- Handles emojis: 💣 → bomb, ✂️ → scissors
- Rejects ambiguous input: "rock or paper", "whatever"

#### **Judge Prompt**
Evaluates rounds with complete game state context:
- Validates both player and bot moves
- Checks bomb usage rules (one-time use)
- Determines winner with explicit reasoning
- Updates game state

#### **Response Generation Prompt**
Generates human-friendly round summaries explaining what happened.

---

### ✅ 2. Glue Code (Minimal)

| File | Purpose |
|------|---------|
| [`main.py`](ai_judge/main.py) | Game loop orchestration |
| [`judge.py`](ai_judge/judge.py) | LLM call wrappers for each layer |
| [`state.py`](ai_judge/state.py) | Game state management (storage only) |
| [`llm_client.py`](ai_judge/llm_client.py) | Gemini API wrapper |
| [`models.py`](ai_judge/models.py) | Pydantic models for response validation |
| [`utils.py`](ai_judge/utils.py) | JSON parsing and fallback handlers |
| [`bot_strategy.py`](ai_judge/bot_strategy.py) | Intelligent bot move selection |

**Key Design Principle:** Python code handles I/O and state; LLM handles all game logic and rule interpretation.

---

### ✅ 3. README Explanation

## 🧠 Why This Prompt Structure?

### **A. Layered Architecture**

The system uses a **3-layer prompt architecture**:

| Layer | Purpose | Why This Design |
|-------|---------|-----------------|
| **Layer 1: Intent** | Interpret user input | Separates NLU from game logic; handles typos/variations |
| **Layer 2: Judge** | Determine winner | Centralizes all rules in one prompt; enables reasoning |
| **Layer 3: Response** | Generate feedback | Consistent, friendly output format |

### **B. Explicit Classification Rules**

The intent prompt includes **explicit examples** for each category:
```
✅ VALID: "rock", "stone", "rokc", "💣"
❌ UNCLEAR: "rock or paper", "the strong one"
❌ INVALID: "hello", "123", gibberish
```

**Why?** LLMs perform better with clear boundaries and examples. Without explicit rules, the model might:
- Guess "special move" means bomb when user is confused
- Accept "maybe rock" as a valid move
- Interpret offensive content as a game move

### **C. Complete Game State in Judge Prompt**

The judge prompt receives ALL relevant context:
```
- Round number: {round_number}
- Player move: {player_move}
- Bot move: {bot_move}
- Player bomb already used? {player_bomb_used}
- Bot bomb already used? {bot_bomb_used}
- Current scores
```

**Why?** The LLM needs full context to:
- Enforce bomb one-time-use rule
- Understand game progression
- Make consistent decisions across rounds

### **D. Structured JSON Output**

All prompts request **strict JSON format** with specific fields:
```json
{
    "interpreted_move": "rock",
    "confidence": 0.95,
    "reasoning": "User explicitly said rock"
}
```

**Why?** 
- Reliable parsing (no regex on free text)
- Pydantic validation catches malformed responses
- Clear contract between LLM and code

### **E. Step-by-Step Instructions**

The judge prompt includes explicit steps:
```
Step 1: Validate player's move
Step 2: Validate bot's move
Step 3: Check bomb usage rules
Step 4: Decide winner
Step 5: Explain reasoning
```

**Why?** Chain-of-thought prompting improves accuracy on multi-step reasoning tasks.

---

## ⚠️ Failure Cases Considered

### **1. Malformed LLM Output**

| Problem | Solution |
|---------|----------|
| Invalid JSON | `utils.py` extracts JSON from mixed text |
| Missing fields | Pydantic models with defaults |
| Wrong data types | Type coercion in parsing |
| Complete failure | Fallback responses in `create_fallback_*()` |

### **2. Ambiguous User Input**

| Input | Handling |
|-------|----------|
| "rock or paper" | Marked UNCLEAR (opponent wins) |
| "maybe scissors" | Marked UNCLEAR (opponent wins) |
| "the special move" | NOT interpreted as bomb; marked UNCLEAR |
| Empty input | Marked INVALID |

### **3. Game Rule Edge Cases**

| Scenario | Handling |
|----------|----------|
| Bomb vs Bomb | DRAW (explicit in prompt) |
| Bomb used twice | INVALID (opponent wins) |
| Both moves invalid | DRAW |
| Typos ("rokc") | Interpreted with confidence score |

### **4. API/Network Failures**

| Failure | Recovery |
|---------|----------|
| API timeout | Retry logic in `llm_client.py` |
| Rate limiting | Exponential backoff |
| Invalid API key | Clear error message |
| Complete failure | Fallback responses allow game to continue |

### **5. Adversarial Input**

| Input Type | Handling |
|------------|----------|
| Prompt injection | System prompt establishes strict role |
| Gibberish | Classified as INVALID |
| Offensive content | Classified as INVALID |
| Very long input | Truncation before sending to LLM |

---

## 🚀 Quick Start

### Installation
```bash
cd ai_judge
pip install -r requirements.txt
```

### Set API Key
```bash
# Option A: Environment variable
export GOOGLE_API_KEY=your_api_key_here

# Option B: Create .env file
echo "GOOGLE_API_KEY=your_api_key" > .env
```

### Run the Game
```bash
# CLI version
python main.py

# With options
python main.py --rounds 5

# Streamlit web app
streamlit run streamlit_app.py
```

---

## 📁 Project Structure

```
Rock_paper_scissor_AI_judge/
├── README.md                 # This file (deliverables)
├── requirements.txt          # Python dependencies
└── ai_judge/
    ├── main.py               # CLI game loop
    ├── streamlit_app.py      # Web UI
    ├── prompts.py            # ⭐ All prompts (game logic)
    ├── judge.py              # LLM call orchestration
    ├── state.py              # Game state management
    ├── llm_client.py         # Gemini API wrapper
    ├── models.py             # Pydantic response models
    ├── bot_strategy.py       # Intelligent bot logic
    └── utils.py              # Parsing utilities
```

---

## 📊 Example Game Flow

```
>>> I think I'll throw a rock

🔍 Interpreting your move...
   ✅ Status: VALID MOVE
   📝 Reason: User mentions "rock" clearly
   🎯 Confidence: 95%

🤖 BOT played: SCISSORS
   └─ Strategy: Pattern analysis suggests player prefers rock

⚖️  AI Judge is evaluating...

📍 ROUND 1 RESULTS
🎮 Player's Move: 🪨 Rock
🤖 Bot's Move: ✂️ Scissors
🏆 WINNER: PLAYER! 🎉
📜 Rule Applied: Rock beats scissors
📊 Score: Player 1 - 0 Bot
```

---

## ⚠️ Constraints Met

- ✅ No hardcoded rock-paper-scissors logic in Python
- ✅ No regex for winner determination  
- ✅ LLM explains all decisions with reasoning
- ✅ All LLM responses are validated JSON (Pydantic)
- ✅ Graceful error handling with fallbacks
- ✅ Prompts are readable and easily editable
- ✅ Clean, modular code with type hints

---

## 📈 Potential Improvements

1. **Streaming responses** - Show LLM "thinking" in real-time
2. **Multi-turn memory** - LLM remembers previous rounds for smarter strategies
3. **Prompt caching** - Reduce latency for repeated patterns
4. **Fine-tuned model** - Smaller, specialized model for this game
5. **Comprehensive test suite** - Automated tests for all edge cases

---

## 📄 License

Created for the **upliance.ai Applied AI Engineer** assignment.
