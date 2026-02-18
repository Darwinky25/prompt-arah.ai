# ==============================================================================
# DETECTION PATTERNS — Query Type Classification
# ==============================================================================
#
# Pattern-pattern ini digunakan oleh rules.py untuk mendeteksi intent user
# dan memodifikasi prompt secara conditional.
#
# IMPROVEMENT v2.1:
# - Off-topic detection menggunakan POSITIVE pattern matching
#   (mendeteksi topik non-akademik) alih-alih hanya negative_keywords
# - Added regex patterns for more flexible matching
# ==============================================================================

import re
from typing import List, Dict, Optional

from .config import logger


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# QUERY PATTERNS REGISTRY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

QUERY_PATTERNS = {
    "grade_calculation": {
        "keywords": [
            "hitung nilai", "berapa nilai", "berapa yang dibutuhkan",
            "target nilai", "grade rescue", "naik nilai", "perbaiki nilai",
            "berapa UAS", "berapa UTS", "butuh berapa", "nilai minimal",
            "supaya dapat A", "supaya dapat B", "supaya lulus",
            "bisa dapat A", "bisa dapat B", "mungkin nggak",
        ],
        "regex_patterns": [
            r"(berapa|butuh|harus|perlu)\s*(nilai|score|angka)",
            r"(supaya|biar|agar)\s*(dapat|dapet|bisa)\s*[A-E]",
            r"nilai\s*(uas|uts|tugas)\s*(berapa|minimal|harus)",
        ],
        "action": "trigger_grade_calculator",
        "inject_fragment": "NUMERIC_SAFETY_FRAGMENT",
    },

    "schedule_query": {
        "keywords": [
            "jadwal", "hari apa", "jam berapa", "bentrok", "kuliah apa",
            "hari senin", "hari selasa", "hari rabu", "hari kamis",
            "hari jumat", "hari sabtu", "kelas apa",
        ],
        "regex_patterns": [
            r"jadwal\s*(kuliah|kelas|hari|minggu)",
            r"(bentrok|tabrakan|overlap)",
            r"hari\s*(senin|selasa|rabu|kamis|jumat|sabtu)",
        ],
        "action": "rag_search_schedule",
        "inject_fragment": None,
    },

    "transcript_query": {
        "keywords": [
            "transkrip", "nilai saya", "IPK", "IPS", "mata kuliah",
            "sudah ambil", "sudah lulus", "belum lulus",
            "prasyarat", "prerequisite",
        ],
        "regex_patterns": [
            r"\b(transkrip|transcript)\b",
            r"\b(ipk|ips)\s*(saya|ku|gue|gw)?",
            r"(sudah|udah|belum)\s*(ambil|lulus|selesai)",
        ],
        "action": "rag_search_transcript",
        "inject_fragment": None,
    },

    "planning_request": {
        "keywords": [
            "rencana semester", "susun jadwal", "ambil apa",
            "rekomendasi mata kuliah", "pilih mata kuliah",
            "semester depan", "mau ambil apa",
        ],
        "regex_patterns": [
            r"(rencana|planning|plan)\s*(semester|kuliah|studi)",
            r"(susun|bikin|buat)\s*(jadwal|rencana)",
            r"(ambil|pilih|rekomendasi)\s*(mata\s*kuliah|mk|matkul)",
        ],
        "action": "suggest_planner",
        "inject_fragment": None,
    },

    "emotional_distress": {
        "keywords": [
            "frustasi", "stress", "takut", "gagal", "bingung",
            "putus asa", "tidak bisa", "mau nyerah", "overwhelm",
            "drop out", "DO", "skorsing", "depresi", "cemas",
            "malu", "kecewa", "sedih",
        ],
        "regex_patterns": [
            r"(frustasi|frustrasi|stress|stres|depresi|cemas)",
            r"(mau|pengen|ingin)\s*(nyerah|menyerah|berhenti|quit)",
            r"(ga|gak|tidak|tdk)\s*(bisa|mampu|sanggup|kuat)",
            r"(putus\s*asa|hopeless|overwhelm)",
        ],
        "action": "emotional_support_mode",
        "inject_fragment": "EMOTIONAL_SAFETY_FRAGMENT",
    },

    "off_topic": {
        # IMPROVEMENT v2.1: Positive pattern detection for non-academic topics
        # Instead of only checking absence of academic keywords,
        # we actively detect known non-academic patterns.
        "positive_patterns": [
            r"\b(politik|pemilu|pilpres|pilkada|partai)\b",
            r"\b(gosip|artis|selebriti|drama|drakor|kdrama)\b",
            r"\b(resep|masak|makanan|restoran)\b",
            r"\b(game|gaming|mobile\s*legend|ff|pubg|genshin)\b",
            r"\b(pacaran|gebetan|mantan|jodoh|cinta)\b",
            r"\b(crypto|bitcoin|saham|forex|trading)\b",
            r"\b(horor|cerita\s*seram|paranormal)\b",
            r"\b(cuaca|ramalan|zodiak|shio)\b",
        ],
        "negative_keywords": [  # If NONE of these academic keywords present
            "kuliah", "kampus", "nilai", "IPK", "semester", "mata kuliah",
            "jadwal", "dosen", "tugas", "ujian", "skripsi", "magang",
            "karir", "kerja", "belajar", "akademik",
        ],
        "action": "polite_redirect",
        "inject_fragment": "OFF_TOPIC_FRAGMENT",
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DETECTION ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def detect_query_patterns(user_input: str) -> List[str]:
    """
    Detect all matching query patterns from user input.

    Uses multi-level matching:
    1. Keyword substring match (fast)
    2. Regex pattern match (flexible)
    3. Off-topic: positive pattern + negative keyword check

    Args:
        user_input: Raw user input text

    Returns:
        List of matched pattern keys (e.g., ["grade_calculation", "emotional_distress"])
    """
    if not user_input or not user_input.strip():
        return []

    input_lower = user_input.lower()
    matched = []

    for pattern_key, config in QUERY_PATTERNS.items():
        if pattern_key == "off_topic":
            # Special handling: off-topic uses dual detection
            if _detect_off_topic(input_lower, config):
                matched.append(pattern_key)
            continue

        # Standard patterns: keyword OR regex match
        if _match_keywords(input_lower, config.get("keywords", [])):
            matched.append(pattern_key)
            continue

        if _match_regex_patterns(input_lower, config.get("regex_patterns", [])):
            matched.append(pattern_key)

    logger.debug(f"Pattern detection: input='{user_input[:50]}...' matches={matched}")
    return matched


def get_pattern_action(pattern_key: str) -> Optional[str]:
    """Get the action associated with a pattern key."""
    config = QUERY_PATTERNS.get(pattern_key)
    return config["action"] if config else None


def get_pattern_fragment(pattern_key: str) -> Optional[str]:
    """Get the fragment name to inject for a pattern key."""
    config = QUERY_PATTERNS.get(pattern_key)
    return config.get("inject_fragment") if config else None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# INTERNAL HELPERS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def _match_keywords(text: str, keywords: list) -> bool:
    """Fast substring match against keyword list."""
    return any(kw in text for kw in keywords)


def _match_regex_patterns(text: str, patterns: list) -> bool:
    """Regex pattern match against user input."""
    for pattern in patterns:
        try:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        except re.error:
            logger.warning(f"Invalid regex in detection: {pattern}")
    return False


def _detect_off_topic(text: str, config: dict) -> bool:
    """
    IMPROVED off-topic detection using dual strategy:
    1. Positive: Does the input match known non-academic patterns?
    2. Negative: Does the input lack ALL academic keywords?

    Returns True only if BOTH conditions are met (high confidence).
    """
    # Check positive patterns (known non-academic topics)
    has_non_academic = False
    for pattern in config.get("positive_patterns", []):
        try:
            if re.search(pattern, text, re.IGNORECASE):
                has_non_academic = True
                break
        except re.error:
            continue

    # Check negative keywords (absence of academic context)
    has_academic = any(kw in text for kw in config.get("negative_keywords", []))

    # Off-topic = matches non-academic pattern AND has no academic keywords
    return has_non_academic and not has_academic
