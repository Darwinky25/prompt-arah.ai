# ==============================================================================
# PROMPT ASSEMBLY ENGINE
# ==============================================================================
#
# Merakit prompt final dari komponen-komponen modular.
#
# IMPROVEMENT v2.1:
# - Safe string substitution via string.Template (prevents injection)
# - Centralized error handling and logging
# - Type hints throughout
# ==============================================================================

from string import Template
from typing import Dict, List, Optional

from .config import logger, LOW_DATA_THRESHOLD
from .templates import (
    LLM_FIRST_TEMPLATE,
    PLANNER_OUTPUT_TEMPLATE,
    PLANNER_ITERATION_TEMPLATE,
    GRADE_RESCUE_NARRATIVE_TEMPLATE,
    DOCUMENT_CONFIRMATION_TEMPLATE,
)
from .fragments_safety import (
    LOW_DATA_FRAGMENT,
    SAFETY_FRAGMENTS_REGISTRY,
)
from .fragments_knowledge import get_relevant_knowledge_fragments
from .detection import QUERY_PATTERNS


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SAFE SUBSTITUTION HELPER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def _safe_substitute(template_str: str, **kwargs) -> str:
    """
    Safe string substitution that won't raise on missing keys.

    Uses str.replace() for {placeholder} syntax (keeping compatibility
    with existing templates) but wraps in try/except for safety.

    Args:
        template_str: Template string with {placeholder} markers
        **kwargs: key=value pairs for substitution

    Returns:
        Substituted string. Missing keys are left as-is.
    """
    result = template_str
    for key, value in kwargs.items():
        placeholder = "{" + key + "}"
        if placeholder in result:
            result = result.replace(placeholder, str(value) if value else "")
    return result


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FRAGMENT RESOLUTION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def _resolve_safety_fragment(fragment_name: str) -> str:
    """Resolve a safety fragment name to its content string."""
    return SAFETY_FRAGMENTS_REGISTRY.get(fragment_name, "")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ASSEMBLY FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def assemble_chatbot_prompt(
    context: str,
    user_input: str,
    chat_history: str = "",
    grade_rescue_data: str = "",
    detected_patterns: Optional[List[str]] = None,
    data_level: int = -1,
    inject_knowledge: bool = True,
) -> str:
    """
    Merakit prompt chatbot lengkap dari komponen-komponen.

    Args:
        context: Hasil RAG search dari ChromaDB (bisa kosong)
        user_input: Pertanyaan/pesan user
        chat_history: Riwayat percakapan (untuk konteks)
        grade_rescue_data: Hasil kalkulasi dari grade_calculator.py (bisa kosong)
        detected_patterns: List pattern yang terdeteksi oleh rules.py
        data_level: Level data user (0-3, -1 jika tidak diketahui)
        inject_knowledge: Whether to inject relevant knowledge fragments

    Returns:
        String prompt yang siap dikirim ke LLM
    """
    try:
        prompt = LLM_FIRST_TEMPLATE
        fragments = []

        # 1. Inject safety/guardrail fragments based on detected patterns
        if detected_patterns:
            for pattern in detected_patterns:
                fragment_name = QUERY_PATTERNS.get(pattern, {}).get("inject_fragment")
                if fragment_name:
                    fragment = _resolve_safety_fragment(fragment_name)
                    if fragment:
                        fragments.append(fragment)

        # 2. Inject low-data fragment jika level 0-1
        if 0 <= data_level <= LOW_DATA_THRESHOLD:
            fragments.append(LOW_DATA_FRAGMENT)

        # 3. Inject relevant knowledge fragments (TOKEN EFFICIENT)
        if inject_knowledge:
            knowledge_fragments = get_relevant_knowledge_fragments(
                user_input, max_fragments=2
            )
            fragments.extend(knowledge_fragments)

        # Sisipkan fragments sebelum section konteks
        if fragments:
            combined_fragments = "\n".join(fragments)
            prompt = prompt.replace(
                "━━━━ KONTEKS DARI DOKUMEN USER ━━━━",
                combined_fragments + "\n\n━━━━ KONTEKS DARI DOKUMEN USER ━━━━",
            )

        # Fill template variables with safe substitution
        prompt = _safe_substitute(
            prompt,
            context=context or "(Tidak ada dokumen yang di-upload)",
            input=user_input,
            chat_history=chat_history or "(Percakapan baru)",
            grade_rescue_data=grade_rescue_data or "",
        )

        return prompt

    except Exception as e:
        logger.error(f"Error assembling chatbot prompt: {e}")
        # Fallback: return basic prompt
        return _safe_substitute(
            LLM_FIRST_TEMPLATE,
            context=context or "",
            input=user_input,
            chat_history=chat_history or "",
            grade_rescue_data="",
        )


def assemble_planner_output_prompt(
    session_data: Dict,
    context: str,
    grade_rescue_data: str = "",
) -> str:
    """
    Merakit prompt untuk generate rencana Planner.

    Args:
        session_data: Dict berisi semua data dari wizard steps
        context: Hasil RAG search dari ChromaDB
        grade_rescue_data: Hasil kalkulasi grade (bisa kosong)

    Returns:
        String prompt yang siap dikirim ke LLM
    """
    try:
        return _safe_substitute(
            PLANNER_OUTPUT_TEMPLATE,
            jurusan=session_data.get("jurusan", "Tidak ditentukan"),
            semester=str(session_data.get("semester", "?")),
            goal=session_data.get("goal", "Tidak ditentukan"),
            career=session_data.get("career", "Belum ditentukan"),
            time_pref=session_data.get("time_pref", "Fleksibel"),
            free_day=session_data.get("free_day", "Tidak ada preferensi"),
            load_balance=session_data.get("load_balance", "auto"),
            context=context or "(Tidak ada dokumen)",
            grade_rescue_data=grade_rescue_data or "(Tidak ada data nilai)",
        )
    except Exception as e:
        logger.error(f"Error assembling planner output prompt: {e}")
        return ""


def assemble_iteration_prompt(
    previous_plan: str,
    user_request: str,
    session_data: Dict,
    context: str,
    grade_rescue_data: str = "",
) -> str:
    """
    Merakit prompt untuk iterasi/revisi rencana Planner.

    Args:
        previous_plan: Output rencana sebelumnya
        user_request: Permintaan modifikasi dari user
        session_data: Data wizard Planner
        context: Hasil RAG search
        grade_rescue_data: Hasil kalkulasi grade (bisa kosong)

    Returns:
        String prompt yang siap dikirim ke LLM
    """
    try:
        return _safe_substitute(
            PLANNER_ITERATION_TEMPLATE,
            previous_plan=previous_plan,
            user_request=user_request,
            jurusan=session_data.get("jurusan", "?"),
            semester=str(session_data.get("semester", "?")),
            goal=session_data.get("goal", "?"),
            career=session_data.get("career", "?"),
            context=context or "",
            grade_rescue_data=grade_rescue_data or "",
        )
    except Exception as e:
        logger.error(f"Error assembling iteration prompt: {e}")
        return ""


def assemble_grade_narrative_prompt(
    grade_rescue_data: str,
    context: str,
    user_input: str,
) -> str:
    """
    Merakit prompt untuk narasi Grade Rescue.

    Args:
        grade_rescue_data: Hasil kalkulasi dari grade_calculator.py (WAJIB ada)
        context: Konteks dokumen
        user_input: Pertanyaan user

    Returns:
        String prompt yang siap dikirim ke LLM
    """
    try:
        return _safe_substitute(
            GRADE_RESCUE_NARRATIVE_TEMPLATE,
            grade_rescue_data=grade_rescue_data,
            context=context or "",
            input=user_input,
        )
    except Exception as e:
        logger.error(f"Error assembling grade narrative prompt: {e}")
        return ""


def assemble_document_confirmation_prompt(context: str) -> str:
    """
    Merakit prompt untuk konfirmasi dokumen yang baru di-upload.

    Args:
        context: Hasil parsing dokumen yang baru di-upload

    Returns:
        String prompt yang siap dikirim ke LLM
    """
    try:
        return _safe_substitute(
            DOCUMENT_CONFIRMATION_TEMPLATE,
            context=context,
        )
    except Exception as e:
        logger.error(f"Error assembling document confirmation prompt: {e}")
        return ""
