# Multi-Persona AI Assistant

> A modular prompt engineering system that transforms a single AI assistant into multiple distinct personalities, each responding to the same financial events with unique tone and style.

## Overview

This project demonstrates a **4-layer prompt architecture** for building personality-driven AI assistants. Given a user's financial activity (recording an expense, hitting a savings milestone, etc.), the system generates contextual responses in one of three personas — all while maintaining strict safety guardrails.

The assistant character is a capybara named **Buddy** — a laid-back, relatable mascot that makes financial tracking feel less like a chore and more like chatting with a friend.

## Architecture

### 4-Layer Prompt Stack

Every API call assembles a system prompt from modular markdown files, stacked in strict priority order:

```
┌─────────────────────────────────────┐
│  Layer 0: SAFETY_LAYER.md           │  ← Always first. Content red lines,
│  (Absolute safety rules)            │     keyword blocklist, degradation rules
├─────────────────────────────────────┤
│  Layer 1: PERSONA_*.md              │  ← One of 3 personality definitions
│  (Character identity & tone)        │     (warm / sarcastic / humorous)
├─────────────────────────────────────┤
│  Layer 2: SCENARIO_RULES.md         │  ← 20+ trigger-based scenario handlers
│       or  QUOTE_RULES.md            │     OR free-form contextual replies
├─────────────────────────────────────┤
│  Layer 3: User Context              │  ← Runtime: query, behavior variables,
│  (Injected at call time)            │     user profile, scenario values
└─────────────────────────────────────┘
```

**Why layered?** Each layer can be iterated independently. You can add a new persona without touching safety rules, or add a new scenario without modifying any persona file. The safety layer is always injected first, ensuring guardrails cannot be overridden by persona-specific instructions.

### Three Personas

| Persona | Style | How It Responds | Example (7-day streak) |
|---------|-------|-----------------|------------------------|
| **Warm & Comforting** | Gentle, empathetic friend | Finds emotional resonance in records; uses soft metaphors and warm encouragement | "七天的小确幸都被好好记录下来了呢" |
| **Sarcastic & Witty** | Playful teasing friend | Roasts behavior (never the person); wraps care in backhanded compliments | "才7天就想庆祝？行吧，算你有毅力" |
| **Humorous & Creative** | Joke-cracking friend | Personifies wallets and budgets; finds absurd angles on mundane transactions | "恭喜！账本解锁连续签到7天成就" |

Each persona has carefully calibrated "intensity controls" — for example, the sarcastic persona dials down its edge during emotional or health-related scenarios, switching to an "awkwardly caring" mode instead.

### Intelligent Routing

Not every transaction deserves a response. The system uses a 3-step routing pipeline:

```
User Input → Frequency Check → Scenario Detection → Persona Application
              ↓                  ↓                    ↓
          "never" → skip     matched → SCENARIO     → generate with
          "occasional" →     route                     persona style
            only if scenario
          "always" →         no match → QUOTE        → generate with
            always respond   route                     user profile
```

- **Frequency settings** (`never` / `occasional` / `always`) act as the first gate
- **Scenario detection** checks for 20+ behavioral triggers (streaks, budget alerts, emotional states, etc.)
- **Persona application** generates the response using the selected personality

## Tech Stack

- **Backend:** Python + built-in `http.server` (zero-dependency web server)
- **AI:** Claude API (Anthropic) — `claude-sonnet-4-20250514`
- **Prompt Management:** Modular markdown files (hot-swappable, version-controllable)
- **Frontend:** Vanilla HTML/CSS/JS (single-file, no build step)

## Project Structure

```
multi-persona-ai-assistant/
├── app.py                          # Web server with /api/reply and /api/batch endpoints
├── demo.py                         # CLI demo with 10 pre-built test cases
├── index.html                      # Interactive web UI for testing personas
├── requirements.txt
├── .gitignore
└── prompts/
    ├── SAFETY_LAYER.md             # Layer 0: Absolute safety rules & content red lines
    ├── PERSONA_WARM.md             # Layer 1: Warm & comforting personality
    ├── PERSONA_SARCASTIC.md        # Layer 1: Sarcastic & witty personality
    ├── PERSONA_HUMOROUS.md         # Layer 1: Humorous & creative personality
    ├── SCENARIO_RULES.md           # Layer 2: 20+ trigger-based scenario definitions
    └── QUOTE_RULES.md              # Layer 2: Free-form contextual reply rules
```

## Quick Start

1. **Clone the repo**
   ```bash
   git clone https://github.com/YOUR_USERNAME/multi-persona-ai-assistant.git
   cd multi-persona-ai-assistant
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set your API key**
   ```bash
   export ANTHROPIC_API_KEY=your_key_here
   ```

4. **Run the web demo**
   ```bash
   python app.py
   ```

5. **Open in browser**
   ```
   http://localhost:8080
   ```

Or run the CLI demo to see all personas respond to 10 test cases:
```bash
python demo.py
```

## Key Design Decisions

- **Modular prompt files** allow independent persona iteration without touching code — product writers can edit markdown, developers don't need to redeploy
- **Safety layer is always injected first**, regardless of persona — this architectural guarantee means no persona can override content policies
- **30-character response limit** ensures concise, chat-bubble-friendly outputs that feel natural in a mobile UI context
- **Scenario rules and persona definitions are fully decoupled** — adding a new scenario (e.g., "birthday detected") requires zero changes to persona files, and vice versa
- **Forced degradation on sensitive scenarios** — when emotional distress or health concerns are detected, all personas automatically shift to a gentler tone, even the sarcastic one
- **Keyword blocklist as Layer 0 priority** — certain input patterns (e.g., references to harmful substances) immediately return `null` before any persona logic executes

## 20+ Supported Scenarios

The system recognizes and responds to a wide range of financial activity patterns:

**Milestones & Achievements**
- Consecutive recording streaks (7, 30, 100, 300 days)
- Cumulative recording milestones (30, 100, 300, 500 days)
- First record, first income, first category usage

**Budget & Financial Alerts**
- Total budget utilization warnings (80%, 100%)
- Category-specific budget alerts
- Large expense detection
- Subscription expense reminders
- Budget setup suggestions

**Engagement & Retention**
- Inactive user comeback reminders
- Daily high-frequency recording recognition
- Weekly Monday encouragement
- Holiday greetings (8 major holidays)

**Emotional Intelligence**
- Emotional state detection (automatic persona degradation)
- Health concern detection (automatic care mode)
- Blocked keyword filtering (immediate null response)

**Contextual**
- Todo/schedule time conflict warnings
- Ideas with action requests
- Free-form contextual responses based on user profile

---

Built as a product exploration to validate multi-persona AI interaction patterns for financial wellness applications.
