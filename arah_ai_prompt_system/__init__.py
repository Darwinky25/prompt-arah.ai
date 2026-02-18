# ==============================================================================
# arah_ai_prompt_system — Modular Prompt Architecture for arah.ai
# ==============================================================================
#
# VERSION: 2.1 (Modular Refactor)
#
# USAGE:
#   from arah_ai_prompt_system import (
#       assemble_chatbot_prompt,
#       assemble_planner_output_prompt,
#       assemble_iteration_prompt,
#       assemble_grade_narrative_prompt,
#       assemble_document_confirmation_prompt,
#       get_planner_step_content,
#       detect_query_patterns,
#       get_relevant_knowledge_fragments,
#   )
#
# MODUL:
#   config.py              — Centralized configuration & constants
#   meta_instruction.py    — META_INSTRUCTION firmware string
#   templates.py           — All LLM prompt templates
#   fragments_safety.py    — 10 safety/guardrail fragments
#   fragments_knowledge.py — 8 knowledge injection fragments + matching
#   planner.py             — Deterministic wizard steps & flow
#   detection.py           — Query type classification patterns
#   assembly.py            — Prompt assembly engine
#   examples.py            — Golden standard response examples
#   testing.py             — Testing checklist & report generation
#
# ==============================================================================

from .config import (
    VERSION,
    MAX_KNOWLEDGE_FRAGMENTS,
    MAX_SAFETY_FRAGMENTS,
    LOW_DATA_THRESHOLD,
    FUZZY_MATCH_THRESHOLD,
    SYNONYM_MAP,
    CAREER_OPTIONS_BY_FIELD,
    JURUSAN_ALIASES,
    get_career_options,
)

from .meta_instruction import META_INSTRUCTION

from .templates import (
    LLM_FIRST_TEMPLATE,
    ONBOARDING_MESSAGE,
    PLANNER_OUTPUT_TEMPLATE,
    PLANNER_ITERATION_TEMPLATE,
    GRADE_RESCUE_NARRATIVE_TEMPLATE,
    DOCUMENT_CONFIRMATION_TEMPLATE,
)

from .fragments_safety import (
    EMOTIONAL_SAFETY_FRAGMENT,
    CRISIS_SAFETY_FRAGMENT,
    ACADEMIC_INTEGRITY_FRAGMENT,
    OFF_TOPIC_FRAGMENT,
    LOW_DATA_FRAGMENT,
    DATA_CONFLICT_FRAGMENT,
    NUMERIC_SAFETY_FRAGMENT,
    CONVERSATION_REPAIR_FRAGMENT,
    CLARIFICATION_FRAGMENT,
    SYSTEM_ERROR_FRAGMENT,
    SAFETY_FRAGMENTS_REGISTRY,
    get_safety_fragment,
)

from .fragments_knowledge import (
    KNOWLEDGE_GRADING_SYSTEM,
    KNOWLEDGE_SKS_SYSTEM,
    KNOWLEDGE_PREREQUISITES,
    KNOWLEDGE_GRADE_RESCUE,
    KNOWLEDGE_STUDY_STRATEGIES,
    KNOWLEDGE_TIME_MANAGEMENT,
    KNOWLEDGE_CAREER_PATHS,
    KNOWLEDGE_FURTHER_STUDY,
    KNOWLEDGE_FRAGMENTS_REGISTRY,
    get_relevant_knowledge_fragments,
)

from .planner import (
    PLANNER_STEP_QUESTIONS,
    PLANNER_FLOW,
    get_career_step,
    get_planner_step_content,
)

from .detection import (
    QUERY_PATTERNS,
    detect_query_patterns,
    get_pattern_action,
    get_pattern_fragment,
)

from .assembly import (
    assemble_chatbot_prompt,
    assemble_planner_output_prompt,
    assemble_iteration_prompt,
    assemble_grade_narrative_prompt,
    assemble_document_confirmation_prompt,
)

from .examples import RESPONSE_EXAMPLES

from .testing import (
    TESTING_CHECKLIST,
    run_test,
    generate_test_report,
)


__all__ = [
    # Config
    "VERSION",
    "MAX_KNOWLEDGE_FRAGMENTS",
    "MAX_SAFETY_FRAGMENTS",
    "LOW_DATA_THRESHOLD",
    "FUZZY_MATCH_THRESHOLD",
    "SYNONYM_MAP",
    "CAREER_OPTIONS_BY_FIELD",
    "JURUSAN_ALIASES",
    "get_career_options",
    # Meta Instruction
    "META_INSTRUCTION",
    # Templates
    "LLM_FIRST_TEMPLATE",
    "ONBOARDING_MESSAGE",
    "PLANNER_OUTPUT_TEMPLATE",
    "PLANNER_ITERATION_TEMPLATE",
    "GRADE_RESCUE_NARRATIVE_TEMPLATE",
    "DOCUMENT_CONFIRMATION_TEMPLATE",
    # Safety Fragments
    "EMOTIONAL_SAFETY_FRAGMENT",
    "CRISIS_SAFETY_FRAGMENT",
    "ACADEMIC_INTEGRITY_FRAGMENT",
    "OFF_TOPIC_FRAGMENT",
    "LOW_DATA_FRAGMENT",
    "DATA_CONFLICT_FRAGMENT",
    "NUMERIC_SAFETY_FRAGMENT",
    "CONVERSATION_REPAIR_FRAGMENT",
    "CLARIFICATION_FRAGMENT",
    "SYSTEM_ERROR_FRAGMENT",
    "SAFETY_FRAGMENTS_REGISTRY",
    "get_safety_fragment",
    # Knowledge Fragments
    "KNOWLEDGE_GRADING_SYSTEM",
    "KNOWLEDGE_SKS_SYSTEM",
    "KNOWLEDGE_PREREQUISITES",
    "KNOWLEDGE_GRADE_RESCUE",
    "KNOWLEDGE_STUDY_STRATEGIES",
    "KNOWLEDGE_TIME_MANAGEMENT",
    "KNOWLEDGE_CAREER_PATHS",
    "KNOWLEDGE_FURTHER_STUDY",
    "KNOWLEDGE_FRAGMENTS_REGISTRY",
    "get_relevant_knowledge_fragments",
    # Planner
    "PLANNER_STEP_QUESTIONS",
    "PLANNER_FLOW",
    "get_career_step",
    "get_planner_step_content",
    # Detection
    "QUERY_PATTERNS",
    "detect_query_patterns",
    "get_pattern_action",
    "get_pattern_fragment",
    # Assembly
    "assemble_chatbot_prompt",
    "assemble_planner_output_prompt",
    "assemble_iteration_prompt",
    "assemble_grade_narrative_prompt",
    "assemble_document_confirmation_prompt",
    # Examples & Testing
    "RESPONSE_EXAMPLES",
    "TESTING_CHECKLIST",
    "run_test",
    "generate_test_report",
]
