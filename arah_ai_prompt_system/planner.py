# ==============================================================================
# PLANNER — Deterministic Wizard Steps & Flow
# ==============================================================================
#
# Pertanyaan wizard Planner di-HARDCODE, BUKAN di-generate LLM.
# Alasan: cepat, gratis, deterministik, consistent.
# LLM hanya dipakai di step GENERATE dan ITERATE.
#
# IMPROVEMENT v2.1:
# - Dynamic career options via config.get_career_options()
# - Jurusan-aware career suggestions
# ==============================================================================

from .config import get_career_options


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PLANNER STEP QUESTIONS (Hardcoded — Deterministic)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PLANNER_STEP_QUESTIONS = {

    # ── STEP 1: DATA ──────────────────────────────────────────────
    "data_has_docs": {
        "question": (
            "Saya sudah punya data kamu:\n"
            "{doc_summary}\n\n"
            "Mau langsung lanjut atau upload data tambahan?"
        ),
        "options": [
            {"id": 1, "label": "▶️ Lanjut dengan data ini", "action": "continue"},
            {"id": 2, "label": "📎 Upload data tambahan", "action": "upload"},
            {"id": 3, "label": "✏️ Ada yang perlu dikoreksi", "action": "correct"},
        ],
        "allow_custom": False,
    },

    "data_no_docs": {
        "question": "Apakah kamu punya dokumen akademik yang bisa di-upload?",
        "options": [
            {"id": 1, "label": "📎 Ya, saya mau upload file", "action": "upload"},
            {"id": 2, "label": "✍️ Tidak, saya isi manual saja", "action": "manual"},
            {"id": 3, "label": "🤷 Bantu saya tanpa data lengkap", "action": "no_data"},
        ],
        "allow_custom": False,
    },

    # ── STEP 2: PROFIL AKADEMIK ──────────────────────────────────
    "profile_jurusan": {
        "question": "Jurusan kamu apa?",
        "options": [
            {"id": 1, "label": "Teknik Informatika"},
            {"id": 2, "label": "Sistem Informasi"},
            {"id": 3, "label": "Manajemen"},
            {"id": 4, "label": "Akuntansi"},
            {"id": 5, "label": "Hukum"},
        ],
        "allow_custom": True,
        "custom_placeholder": "Ketik nama jurusanmu...",
    },

    "profile_semester": {
        "question": "Semester berapa sekarang?",
        "options": [
            {"id": 1, "label": "Semester 1-2 (awal)"},
            {"id": 2, "label": "Semester 3-4 (tengah)"},
            {"id": 3, "label": "Semester 5-6 (atas)"},
            {"id": 4, "label": "Semester 7+ (akhir)"},
        ],
        "allow_custom": True,
        "custom_placeholder": "Atau ketik semester spesifik (misal: 5)...",
    },

    "profile_courses_taken": {
        "question": (
            "Mata kuliah apa saja yang sudah kamu ambil?\n\n"
            "Kamu bisa sebutkan beberapa yang kamu ingat — "
            "tidak perlu lengkap semua."
        ),
        "options": [
            {"id": 1, "label": "Saya sebutkan yang saya ingat", "action": "list"},
            {"id": 2, "label": "Saya tidak ingat detail", "action": "skip"},
        ],
        "allow_custom": True,
        "custom_placeholder": "Ketik mata kuliah yang sudah diambil...",
    },

    # ── STEP 3: TUJUAN ──────────────────────────────────────────
    "goal_main": {
        "question": "Apa tujuan utamamu semester ini?",
        "options": [
            {"id": 1, "label": "🚀 Lulus cepat — ambil SKS maksimal", "value": "fast_graduate"},
            {"id": 2, "label": "📈 IPK tinggi — prioritaskan mata kuliah yang bisa dapat A", "value": "high_gpa"},
            {"id": 3, "label": "⚖️ Seimbang — kuliah, organisasi, dan kehidupan", "value": "balanced"},
            {"id": 4, "label": "💼 Fokus karir tertentu", "value": "career"},
        ],
        "allow_custom": True,
        "custom_placeholder": "Atau ceritakan tujuanmu sendiri...",
    },

    # NOTE: goal_career options are DYNAMIC — use get_career_step() below
    "goal_career": {
        "question": "Karir apa yang kamu targetkan?",
        "options": [],  # Populated dynamically by get_career_step()
        "allow_custom": True,
        "custom_placeholder": "Atau ketik karir targetmu...",
        "condition": "goal == 'career'",
    },

    # ── STEP 4: PREFERENSI JADWAL ────────────────────────────────
    "pref_time": {
        "question": "Preferensi waktu kuliah?",
        "options": [
            {"id": 1, "label": "🌅 Pagi (08:00-12:00)", "value": "morning"},
            {"id": 2, "label": "☀️ Siang-sore (12:00-17:00)", "value": "afternoon"},
            {"id": 3, "label": "🌙 Malam (17:00-21:00)", "value": "evening"},
            {"id": 4, "label": "🔄 Fleksibel", "value": "flexible"},
        ],
        "allow_custom": False,
    },

    "pref_free_day": {
        "question": "Ada hari yang ingin dikosongkan?",
        "options": [
            {"id": 1, "label": "Jumat libur", "value": "friday"},
            {"id": 2, "label": "Sabtu libur", "value": "saturday"},
            {"id": 3, "label": "Jumat & Sabtu libur", "value": "friday_saturday"},
            {"id": 4, "label": "Tidak ada preferensi", "value": "none"},
        ],
        "allow_custom": True,
        "custom_placeholder": "Atau sebutkan hari yang ingin dikosongkan...",
    },

    "pref_load_balance": {
        "question": "Bagaimana distribusi mata kuliah berat yang kamu mau?",
        "options": [
            {"id": 1, "label": "⚖️ Sebar merata setiap hari", "value": "balanced"},
            {"id": 2, "label": "📦 Padatkan di awal minggu, sisa santai", "value": "front_loaded"},
            {"id": 3, "label": "🤖 Terserah AI — carikan yang paling efisien", "value": "auto"},
        ],
        "allow_custom": False,
    },

    # ── STEP 5: REVIEW ──────────────────────────────────────────
    "review": {
        "question": (
            "Saya akan susun rencana dengan data berikut:\n\n"
            "{review_summary}\n\n"
            "Semua sudah benar?"
        ),
        "options": [
            {"id": 1, "label": "✅ Benar, susun rencana!", "action": "generate"},
            {"id": 2, "label": "✏️ Ada yang perlu diubah", "action": "edit"},
        ],
        "allow_custom": True,
        "custom_placeholder": "Atau sebutkan apa yang perlu diubah...",
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PLANNER FLOW DEFINITION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PLANNER_FLOW = {
    "steps_order": [
        "data",        # Step 1: Cek/upload data
        "profile",     # Step 2: Jurusan, semester, MK yang sudah diambil
        "goals",       # Step 3: Tujuan + karir target
        "preferences", # Step 4: Preferensi jadwal
        "review",      # Step 5: Konfirmasi semua data
        "generate",    # Step 6: Generate rencana (LLM call)
        "iterate",     # Step 7: Revisi dan skenario alternatif
    ],

    "skip_rules": {
        "profile": "data_level >= 2 and profile_extracted",
    },

    "sub_steps": {
        "data": ["data_has_docs", "data_no_docs"],
        "profile": ["profile_jurusan", "profile_semester", "profile_courses_taken"],
        "goals": ["goal_main", "goal_career"],
        "preferences": ["pref_time", "pref_free_day", "pref_load_balance"],
        "review": ["review"],
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DYNAMIC CAREER STEP BUILDER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def get_career_step(jurusan: str = "") -> dict:
    """
    Build goal_career step with DYNAMIC career options based on jurusan.

    IMPROVEMENT v2.1: Career options adapt to user's major.
    - Teknik Informatika → SW Engineer, Data Scientist, Cybersec...
    - Manajemen → Consultant, Marketing, PM...
    - Hukum → Advokat, Notaris, Corporate Counsel...

    Args:
        jurusan: User's major (from profile step). If empty, uses defaults.

    Returns:
        Dict with question, options, allow_custom — ready for frontend.
    """
    career_options = get_career_options(jurusan)

    options = [
        {"id": i + 1, "label": career}
        for i, career in enumerate(career_options[:5])  # Max 5 options
    ]

    return {
        "question": "Karir apa yang kamu targetkan?",
        "options": options,
        "allow_custom": True,
        "custom_placeholder": "Atau ketik karir targetmu...",
        "condition": "goal == 'career'",
    }


def get_planner_step_content(
    step_key: str,
    doc_summary: str = "",
    review_summary: str = "",
    jurusan: str = "",
) -> dict:
    """
    Ambil konten pertanyaan untuk step Planner tertentu.

    Args:
        step_key: Key dari PLANNER_STEP_QUESTIONS
        doc_summary: Ringkasan dokumen (untuk step data_has_docs)
        review_summary: Ringkasan data terkumpul (untuk step review)
        jurusan: User's major (untuk dynamic career options)

    Returns:
        Dict berisi question, options, allow_custom — siap dikirim ke frontend.
    """
    # Special handling for goal_career — dynamic options
    if step_key == "goal_career":
        step = get_career_step(jurusan)
    else:
        step = PLANNER_STEP_QUESTIONS.get(step_key)

    if not step:
        return {
            "question": "Step tidak ditemukan.",
            "options": [],
            "allow_custom": False,
        }

    question = step["question"]
    if "{doc_summary}" in question:
        question = question.replace("{doc_summary}", doc_summary)
    if "{review_summary}" in question:
        question = question.replace("{review_summary}", review_summary)

    return {
        "answer": question,
        "type": "planner_step",
        "step_key": step_key,
        "options": step.get("options", []),
        "allow_custom": step.get("allow_custom", False),
        "custom_placeholder": step.get("custom_placeholder", "Ketik jawaban..."),
    }
