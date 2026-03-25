# Multi-Persona AI Assistant

> Most AI assistants have one voice. This one has three — and knows when to shut up.

A modular prompt engineering system that transforms a single LLM into multiple distinct personalities, each responding to financial events with unique tone and style — while maintaining strict safety guardrails through a **layered prompt architecture**.

## Product Insight

### Why Multi-Persona?

User research (1,000+ survey responses) revealed a clear signal: **62.6% of users wanted more personality-driven responses** instead of generic, robotic AI interactions. But "add personality" is a trap — without systematic architecture, you get inconsistency, safety violations, and a maintenance nightmare.

This project solves the **personality-at-scale problem**: how do you give an AI assistant multiple distinct voices while ensuring every response stays safe, contextually appropriate, and within brand guidelines?

### The Design Philosophy

Three principles drove the architecture:

1. **Safety is not a feature — it's a layer.** Safety rules are injected as Layer 0, before any persona logic. No persona can override content policies, because they literally never see the prompt without safety rules already in place.

2. **Personas and scenarios are orthogonal.** A "budget alert" scenario should work identically across all three personas (just with different tone). Coupling them creates a combinatorial explosion. Decoupling them means 3 personas × 20 scenarios = 60 combinations, maintained through just 9 files.

3. **Silence is a valid response.** Not every user action deserves an AI comment. The routing system can return `null` — respecting user attention is a product decision, not a bug.

## Architecture

### 4-Layer Prompt Stack

```
┌─────────────────────────────────────────────────────────┐
│  Layer 0: SAFETY_LAYER                                  │
│  ┌───────────────────────────────────────────────────┐  │
│  │ • 12-keyword blocklist (immediate null)           │  │
│  │ • Content red lines (political, religious, etc.)  │  │
│  │ • Emotional/health auto-degradation rules         │  │
│  │ • Output format constraints (≤30 chars, JSON)     │  │
│  └───────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────┤
│  Layer 1: PERSONA (one of three)                        │
│  ┌─────────────┐ ┌─────────────┐ ┌──────────────────┐  │
│  │    Warm     │ │  Sarcastic  │ │    Humorous      │  │
│  │  暖心治愈   │ │  毒舌吐槽   │ │    风趣幽默      │  │
│  │ empathetic, │ │ playful,    │ │ creative,        │  │
│  │ soft        │ │ edgy        │ │ absurdist        │  │
│  └─────────────┘ └─────────────┘ └──────────────────┘  │
├─────────────────────────────────────────────────────────┤
│  Layer 2: SCENARIO_RULES or QUOTE_RULES                 │
│  ┌───────────────────────────────────────────────────┐  │
│  │ 20+ scenario triggers (streaks, budgets, moods)   │  │
│  │ OR free-form contextual reply rules               │  │
│  └───────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────┤
│  Layer 3: USER CONTEXT (injected at runtime)            │
│  ┌───────────────────────────────────────────────────┐  │
│  │ Transaction data, user profile, behavior signals  │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

**Why this matters in 2026:** As LLM applications move from demos to production, **prompt management becomes a software engineering problem.** This architecture treats prompts as modular, version-controllable, independently testable components — not monolithic strings copy-pasted into API calls.

### Three Personas

| Persona | Identity | Tone Calibration | Example (7-day streak) |
|---------|----------|-------------------|------------------------|
| **Warm** 暖心治愈 | Gentle, empathetic friend | Finds emotional resonance; uses soft metaphors | "七天的小确幸都被好好记录下来了呢" |
| **Sarcastic** 毒舌吐槽 | Playful teasing friend | Roasts behavior (never the person); wraps care in backhanded compliments | "才7天就想庆祝？行吧，算你有毅力" |
| **Humorous** 风趣幽默 | Joke-cracking friend | Personifies objects; finds absurd angles on mundane events | "恭喜！账本解锁连续签到7天成就" |

Each persona includes **intensity calibration rules**:
- The sarcastic persona auto-dials down to "awkwardly caring" during health or emotional events
- The humorous persona avoids jokes when budget overspend is detected
- All personas converge to a gentle baseline when safety degradation triggers

### Intelligent Routing

```
User records a transaction
         │
         ▼
┌─ Frequency Gate ─────────────────────────┐
│  "never"      → return null (respect     │
│  "occasional" → only if scenario matches │
│  "always"     → proceed always           │
└──────────────────────────┬───────────────┘
                           │
                           ▼
┌─ Scenario Detection ─────────────────────┐
│  Check 20+ triggers:                     │
│  • Streak milestones (7/30/100/300 days) │
│  • Budget alerts (80%, 100%)             │
│  • Emotional state signals               │
│  • Holiday calendar                      │
│  • Large expense detection               │
│                                          │
│  Match found → SCENARIO route            │
│  No match    → QUOTE route (if always)   │
│  No match    → null (if occasional)      │
└──────────────────────────────────────────┘
```

**Product insight:** The routing system means the AI doesn't respond to every single transaction. This is deliberate — notification fatigue kills engagement faster than lack of features.

## Supported Scenarios (20+)

**Milestones & Achievements**
- Consecutive streaks (7 / 30 / 100 / 300 days), cumulative milestones, first-record events

**Financial Alerts**
- Budget warnings (total & category-level, at 80% and 100%)
- Large expense detection, subscription reminders, budget setup suggestions

**Engagement & Retention**
- Inactive user comeback, daily high-frequency recognition, weekly encouragement, 8 holiday greetings

**Emotional Intelligence**
- Emotional state detection → auto persona degradation
- Health concern detection → forced gentle mode across all personas
- Keyword blocklist → immediate null response (12 mandatory exclusions)

## Responsible AI Design

This project implements multiple safety-by-design patterns:

| Pattern | Implementation |
|---------|---------------|
| **Safety-first prompt injection** | Layer 0 is always first; personas can't override |
| **Keyword blocklist** | 12 terms trigger immediate null before any generation |
| **Forced degradation** | Emotional/health signals auto-shift all personas to gentle mode |
| **Output constraints** | 30-character limit prevents rambling; JSON schema prevents format drift |
| **Null as a feature** | System can choose NOT to respond — silence is a designed behavior |

## Tech Stack

| Component | Choice | Why |
|-----------|--------|-----|
| **LLM** | Claude API (Sonnet) | Best balance of quality and latency for short-form generation |
| **Prompt storage** | Markdown files | Version-controllable, diff-friendly, editable by non-engineers |
| **Backend** | Python + Flask | Minimal overhead; focus is on prompt architecture, not infrastructure |
| **Frontend** | Vanilla HTML/CSS/JS | Single-file demo, zero build step |

### Why Markdown Prompts?

In production LLM systems, prompts are the new source code. Storing them as `.md` files means:
- **Git-trackable**: Full version history, branching, PR reviews for prompt changes
- **Non-engineer accessible**: Product managers and content writers can iterate without touching Python
- **Hot-swappable**: Change a persona file → restart server → new behavior (no redeployment)
- **Testable**: `demo.py` runs 10 structured test cases across all persona × scenario combinations

## Project Structure

```
multi-persona-ai-assistant/
├── app.py                  # Web server — /api/reply, /api/batch
├── demo.py                 # CLI demo — 10 test cases × 3 personas
├── index.html              # Interactive web UI
├── requirements.txt
└── prompts/
    ├── SAFETY_LAYER.md     # Layer 0: Non-negotiable safety rules
    ├── PERSONA_WARM.md     # Layer 1: Warm persona definition
    ├── PERSONA_SARCASTIC.md# Layer 1: Sarcastic persona definition
    ├── PERSONA_HUMOROUS.md # Layer 1: Humorous persona definition
    ├── SCENARIO_RULES.md   # Layer 2: 20+ trigger-based scenarios
    └── QUOTE_RULES.md      # Layer 2: Free-form contextual replies
```

## Quick Start

```bash
git clone https://github.com/jianizhang123-creator/multi-persona-ai-assistant.git
cd multi-persona-ai-assistant

pip install -r requirements.txt
export ANTHROPIC_API_KEY=your_key_here

# Web demo
python app.py              # → http://localhost:8080

# CLI demo (all personas × 10 test cases)
python demo.py
```

## Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| Layered prompt architecture | Each layer iterable independently; 3 personas × 20 scenarios maintained through 9 files, not 60 |
| Safety as Layer 0 | Architectural guarantee — no persona can override content policies |
| 30-char response limit | Mobile chat bubble constraint; forces conciseness; prevents LLM verbosity |
| Null as designed output | Not every action deserves a response; notification fatigue is the real enemy |
| Persona × scenario decoupling | Adding a scenario requires 0 persona changes; adding a persona requires 0 scenario changes |
| Forced degradation on sensitive signals | Sarcastic persona → "awkwardly caring" when health/emotion detected |

---

*Built to validate that personality-driven AI can be systematically engineered — not just prompt-hacked — through modular, testable, safety-first architecture.*
