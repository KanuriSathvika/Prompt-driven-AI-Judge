"""
Prompts for the AI Judge System.
All game logic lives here in natural language prompts.
"""

# System prompt that establishes the AI's role
SYSTEM_PROMPT = """You are a strict, impartial judge for a game called "Rock-Paper-Scissors Plus".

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

You must be precise, fair, and explain your reasoning clearly.
Always respond in valid JSON format only. No extra text outside JSON."""


# Template for interpreting user's free-text input into a structured move
INTENT_PROMPT_TEMPLATE = """Analyze the following user input and determine their intended game move.

USER INPUT: "{user_input}"

VALID MOVES: rock, paper, scissors, bomb
CLASSIFICATION OPTIONS: rock, paper, scissors, bomb, unclear, invalid

STRICT CLASSIFICATION RULES:

✅ VALID (classify as the move):
- Direct mention: "rock", "paper", "scissors", "bomb"
- Clear synonyms: "stone" = rock, "fist" = rock
- Minor typos with CLEAR intent: "rokc" = rock, "papar" = paper, "scisorrs" = scissors
- Emoji: "💣" = bomb, "✂️" = scissors, "📄" = paper, "🪨" = rock

❌ UNCLEAR (not a valid classification):
- Multiple moves mentioned: "rock or paper", "maybe scissors or rock"
- Uncertain language without clear move: "you decide", "whatever", "hmm"
- Vague references: "the first one", "same as before", "special move", "the strong one"
- Questions without move: "what should I play?"

❌ INVALID (not a valid classification):
- Completely unrelated text: "hello", "how are you", random words
- Numbers only: "123", "42"
- Gibberish: "asdfgh", "xxxxx"
- Empty or whitespace only
- Offensive content
- Commands: "quit", "exit", "help" (these should still be classified as invalid moves)

IMPORTANT:
- Do NOT assume indirect references like "special move" or "powerful one" mean bomb
- Do NOT guess if the user's intent is not clear
- Only classify as a valid move if the user EXPLICITLY mentions it or uses a CLEAR synonym
- When in doubt, use "unclear" or "invalid"

Respond with ONLY this JSON (no extra text):
{{
    "interpreted_move": "rock",
    "confidence": 0.95,
    "reasoning": "User explicitly said rock"
}}

JSON RESPONSE:"""


# Template for judging a round
JUDGE_PROMPT_TEMPLATE = """TASK: Judge this round of Rock-Paper-Scissors Plus.

GAME RULES:
1. Valid moves are: rock, paper, scissors, bomb
2. Standard RPS: rock beats scissors, scissors beats paper, paper beats rock
3. BOMB beats everything (rock, paper, scissors)
4. BOMB vs BOMB = DRAW
5. Same moves = DRAW
6. Each player can use bomb ONLY ONCE per game
7. If a player already used bomb before, using it again = INVALID
8. UNCLEAR or INVALID moves = turn wasted (opponent wins by default)
9. If BOTH moves are invalid/unclear = DRAW

CURRENT ROUND STATE:
- Round number: {round_number}
- Player move (interpreted): {player_move}
- Bot move: {bot_move}
- Has player already used bomb before? {player_bomb_used}
- Has bot already used bomb before? {bot_bomb_used}
- Current Score - Player: {player_score}, Bot: {bot_score}

JUDGING STEPS YOU MUST FOLLOW:
Step 1: Validate the player's move (is it rock/paper/scissors/bomb/unclear/invalid?)
Step 2: Validate the bot's move (same check)
Step 3: Check bomb usage rules (if bomb used, has it been used before?)
Step 4: Decide winner of the round based on rules
Step 5: Explain which rule was applied
Step 6: Provide updated bomb usage state

Respond with ONLY this JSON (no extra text):
{{
    "player_move_validity": "VALID",
    "player_validity_reason": "Rock is a valid move",
    "bot_move_validity": "VALID",
    "bot_validity_reason": "Paper is a valid move",
    "winner": "BOT",
    "rule_applied": "Paper beats rock",
    "explanation": "Bot wins because paper covers rock",
    "player_bomb_used": false,
    "bot_bomb_used": false
}}

JSON RESPONSE:"""


# Template for generating round feedback/summary
RESPONSE_PROMPT_TEMPLATE = """TASK: Generate round feedback for a player.

ROUND DATA:
- Round number: {round_number}
- Player move: {player_move}
- Bot move: {bot_move}
- Move validity: {move_validity}
- Round winner: {round_winner}
- Rule applied: {rule_applied}
- Reason: {reason}

INSTRUCTIONS:
Explain clearly and concisely what happened this round.
Be friendly but informative. Keep it brief (2-4 sentences max).

OUTPUT FORMAT (plain text, no JSON):

Round {round_number}
You played: [player's move]
Bot played: [bot's move]
Result: [PLAYER WINS / BOT WINS / DRAW]
Reason: [brief explanation of why]

RESPONSE:"""

# NOTE: Bot strategy is implemented using rule-based logic in bot_strategy.py
# LLM-based strategy prompts have been removed as they are not used.
