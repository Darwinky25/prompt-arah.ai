# arah.ai Prompt System — Architecture Documentation

**Version:** 2.1 (Modular Refactor)  
**Repository:** `academic_rag_project`  
**Used by:** `core/ai_engine/retrieval/prompt.py`

---

## Overview

arah.ai adalah **AI navigator akademik** untuk mahasiswa universitas Indonesia. Sistem prompt ini mengatur bagaimana AI berkomunikasi — mulai dari personality, safety guardrails, sampai merakit prompt final yang dikirim ke LLM.

### Design Principles (Research-backed)

| # | Principle | Source |
|---|-----------|--------|
| 1 | Zone of Proximal Development — scaffolding, bukan memberikan jawaban | Vygotsky |
| 2 | Self-Determination Theory — autonomy, competence, relatedness | Deci & Ryan |
| 3 | Growth Mindset framing | Dweck |
| 4 | Cognitive Load Theory — pecah info kompleks | Sweller |
| 5 | System 1/2 Thinking — format info sesuai tipe keputusan | Kahneman |
| 6 | Anchoring Prevention — jangan suggestive | Tversky & Kahneman |
| 7 | Motivational Interviewing — reflective listening | Miller & Rollnick |
| 8 | Defense-in-Depth Safety — multiple safety layers | Security Engineering |
| 9 | On-demand Knowledge Injection — token efficiency | Prompt Engineering |
| 10 | Deterministic UX — hardcode where possible | UX Best Practices |
| 11 | 7-Level Confidence Calibration | Epistemic Reasoning |
| 12 | Conditional Fragment Injection — modular prompt assembly | Software Architecture |

---

## Module Map

```
arah_ai_prompt_system/
├── __init__.py              # Public API — all exports
├── config.py                # Constants, career options, synonym map, logging
├── meta_instruction.py      # META_INSTRUCTION firmware (identity, rules)
├── templates.py             # 6 LLM prompt templates
├── fragments_safety.py      # 10 safety/guardrail fragments
├── fragments_knowledge.py   # 8 knowledge fragments + matching engine
├── planner.py               # Deterministic wizard steps & flow
├── detection.py             # Query type classification patterns
├── assembly.py              # Prompt assembly engine (6 functions)
├── examples.py              # 9 golden standard response examples
└── testing.py               # 25+ test checklist + report generation
```

---

## Data Flow

```
User Input
    │
    ▼
┌──────────────┐     ┌───────────────────┐
│ detection.py │────▶│ Pattern Detection  │
│              │     │ (keyword + regex)  │
└──────────────┘     └─────────┬─────────┘
                                │
                    ┌───────────▼───────────┐
                    │    assembly.py         │
                    │                        │
                    │  1. Select template    │
                    │  2. Inject safety      │
                    │     fragments          │
                    │  3. Inject knowledge   │
                    │     fragments          │
                    │  4. Fill variables     │
                    │  5. Return prompt      │
                    └───────────┬────────────┘
                                │
                                ▼
                        Final Prompt → LLM
```

---

## Component Details

### 1. `config.py` — Centralized Configuration

| Constant | Value | Purpose |
|----------|-------|---------|
| `MAX_KNOWLEDGE_FRAGMENTS` | 2 | Token efficiency: max knowledge fragments per request |
| `MAX_SAFETY_FRAGMENTS` | 3 | Max safety fragments per request |
| `LOW_DATA_THRESHOLD` | 1 | Data levels 0-1 trigger LOW_DATA_FRAGMENT |
| `FUZZY_MATCH_THRESHOLD` | 0.75 | For future fuzzy matching |
| `SYNONYM_MAP` | 30+ entries | Indonesian student slang → canonical mapping |
| `CAREER_OPTIONS_BY_FIELD` | 8 jurusan | Dynamic career suggestions per major |

### 2. `meta_instruction.py` — AI Identity Firmware

3-tier directive hierarchy:
1. **Non-Negotiable** (safety, identity) — never overridden
2. **Behavioral** (personality, communication style) — context-adaptive
3. **Stylistic** (formatting, language) — user-adaptive

13 rules covering: identity, language, scope, emotional intelligence, numeric safety, academic integrity, formatting, uncertainty handling, no-data behavior, proactive suggestions, and more.

### 3. `templates.py` — LLM Prompt Templates

| Template | Purpose |
|----------|---------|
| `LLM_FIRST_TEMPLATE` | Main chatbot prompt with 6-step reasoning chain |
| `ONBOARDING_MESSAGE` | First message when new session detected |
| `PLANNER_OUTPUT_TEMPLATE` | Generate semester plan from wizard data |
| `PLANNER_ITERATION_TEMPLATE` | Revise/iterate on existing plan |
| `GRADE_RESCUE_NARRATIVE_TEMPLATE` | Narrate grade calculator results |
| `DOCUMENT_CONFIRMATION_TEMPLATE` | Confirm newly uploaded document |

### 4. `fragments_safety.py` — Safety Fragments (10)

Injected conditionally based on detected patterns:

| Fragment | Trigger |
|----------|---------|
| `EMOTIONAL_SAFETY` | frustasi, stress, takut, gagal... |
| `CRISIS_SAFETY` | depresi, bunuh diri, self-harm |
| `ACADEMIC_INTEGRITY` | buatkan esai, kerjakan tugas... |
| `OFF_TOPIC` | non-academic query detected |
| `LOW_DATA` | data level 0-1 |
| `DATA_CONFLICT` | contradictory RAG results |
| `NUMERIC_SAFETY` | hitung, berapa, IPK calculations |
| `CONVERSATION_REPAIR` | "bukan", "salah", "maksud saya" |
| `CLARIFICATION` | user confused/needs explanation |
| `SYSTEM_ERROR` | graceful error recovery |

### 5. `fragments_knowledge.py` — Knowledge Fragments (8)

Token-efficient domain knowledge injection (~100-300 tokens each):

| Fragment | Topics |
|----------|--------|
| `GRADING_SYSTEM` | Konversi nilai, IPK formula, kategori |
| `SKS_SYSTEM` | Beban studi, IPS-based max SKS |
| `PREREQUISITES` | Jenis prasyarat, jalur kritis |
| `GRADE_RESCUE` | 4 opsi penyelamatan nilai |
| `STUDY_STRATEGIES` | Evidence-based per jenis MK |
| `TIME_MANAGEMENT` | Pomodoro, time blocking, anti-procrastination |
| `CAREER_PATHS` | Timeline semester 1-8, portfolio building |
| `FURTHER_STUDY` | S2/S3, beasiswa LPDP/Fulbright/dll |

**Matching engine** (v2.1 improvement):
- Direct keyword substring match (fast)
- Regex pattern match (flexible)
- Synonym expansion via `SYNONYM_MAP` (slang-aware)

### 6. `planner.py` — Deterministic Wizard

5-step wizard flow (NO LLM needed):
1. **Data** — check/upload documents
2. **Profile** — jurusan, semester, courses taken
3. **Goals** — main goal + career target
4. **Preferences** — time, free day, load balance
5. **Review** — confirm all data

LLM only used in steps 6 (Generate) and 7 (Iterate).

**v2.1 improvement:** Career options are now dynamic per jurusan via `get_career_step()`.

### 7. `detection.py` — Pattern Detection

**v2.1 improvement:** Off-topic detection uses dual strategy:
- **Positive patterns:** actively detect known non-academic topics (politik, game, gosip...)
- **Negative keywords:** check absence of academic context
- Off-topic = positive match AND no academic keywords (high confidence)

### 8. `assembly.py` — Prompt Assembly Engine

6 assembly functions with safe string substitution:

| Function | Use Case |
|----------|----------|
| `assemble_chatbot_prompt()` | Main chatbot — auto-injects safety + knowledge fragments |
| `assemble_planner_output_prompt()` | Generate plan from wizard data |
| `assemble_iteration_prompt()` | Revise existing plan |
| `assemble_grade_narrative_prompt()` | Narrate grade calculations |
| `assemble_document_confirmation_prompt()` | Confirm uploaded doc |
| `get_planner_step_content()` | Get wizard step question + options |

---

## Confidence Calibration (7 Levels)

| Level | Label | Use When |
|-------|-------|----------|
| 6 | CERTAIN | Data from user docs + verified |
| 5 | HIGH | Data from user docs, not verified |
| 4 | MODERATE | General academic knowledge |
| 3 | LOW | Inferred from limited context |
| 2 | SPECULATIVE | Educated guess |
| 1 | INSUFFICIENT | Not enough info, asking for input |
| 0 | CONFLICT | Contradictory data found |

---

## Integration Guide

### For `core/ai_engine/retrieval/prompt.py`:

```python
from arah_ai_prompt_system import (
    assemble_chatbot_prompt,
    detect_query_patterns,
)

# In your main handler:
patterns = detect_query_patterns(user_input)
prompt = assemble_chatbot_prompt(
    context=rag_results,
    user_input=user_input,
    chat_history=history,
    grade_rescue_data=grade_data,
    detected_patterns=patterns,
    data_level=user_data_level,
)
# Send prompt to LLM
```

### For `core/academic/planner.py`:

```python
from arah_ai_prompt_system import (
    get_planner_step_content,
    assemble_planner_output_prompt,
    PLANNER_FLOW,
)

# Get wizard step:
step = get_planner_step_content("profile_jurusan")
# Send step["options"] to frontend

# Generate plan:
prompt = assemble_planner_output_prompt(session_data, context)
```

### For `views.py` (new session):

```python
from arah_ai_prompt_system import ONBOARDING_MESSAGE

# Send ONBOARDING_MESSAGE when new session detected
```

---

## Changelog

### v2.1 (Modular Refactor)
- Split monolithic 3,734-line file into 11 focused modules
- Centralized configuration in `config.py`
- Added `SYNONYM_MAP` (30+ Indonesian student slang mappings)
- Added `CAREER_OPTIONS_BY_FIELD` (8 jurusan with dynamic career options)
- Improved knowledge matching with regex patterns + synonym expansion
- Improved off-topic detection with positive pattern matching
- Safe string substitution in assembly engine
- Added error handling and logging throughout
- Full `__init__.py` with clean public API

### v2.0
- Expanded META_INSTRUCTION with 3-tier directive hierarchy
- Added 6-step internal reasoning chain to LLM_FIRST_TEMPLATE
- Added 7-level confidence calibration
- Expanded Safety Fragments (10 fragments vs 4 in v1.0)
- Added Knowledge Injection Fragments for token efficiency
- Added Response Examples (9 golden standards)
- Added Testing Checklist (25+ tests)
