# ==============================================================================
# CONFIG — Konfigurasi Terpusat untuk Prompt System
# ==============================================================================
#
# Semua magic numbers, default values, dan settings dikumpulkan di sini.
# Ini memudahkan tuning tanpa harus mencari-cari di berbagai file.
#
# ==============================================================================

import logging

# ── Logging Setup ─────────────────────────────────────────────────────────────

logger = logging.getLogger("arah_ai.prompt_system")
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(
        "[%(asctime)s] %(name)s %(levelname)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    logger.addHandler(handler)


# ── Token & Fragment Limits ───────────────────────────────────────────────────

# Maksimal knowledge fragments yang di-inject per request
MAX_KNOWLEDGE_FRAGMENTS = 2

# Maksimal safety fragments yang di-inject per request
MAX_SAFETY_FRAGMENTS = 3

# Data level threshold untuk low-data fragment injection
LOW_DATA_THRESHOLD = 1  # data_level <= ini → inject LOW_DATA_FRAGMENT


# ── Knowledge Fragment Priority ───────────────────────────────────────────────
# Lower number = higher priority

PRIORITY_CRITICAL = 1    # Grading, Grade Rescue
PRIORITY_IMPORTANT = 2   # SKS, Study Strategies, Time Management
PRIORITY_SUPPLEMENTARY = 3  # Career, Further Study, Prerequisites


# ── Fuzzy Matching Settings ───────────────────────────────────────────────────

# Threshold untuk fuzzy matching (0.0 - 1.0, higher = stricter)
FUZZY_MATCH_THRESHOLD = 0.75

# Sinonim dan variasi ejaan umum mahasiswa Indonesia
SYNONYM_MAP = {
    # Variasi IPK
    "gpa": "ipk",
    "ip": "ipk",
    "ip kumulatif": "ipk",
    "indeks prestasi": "ipk",

    # Variasi IPS
    "ip semester": "ips",

    # Variasi SKS
    "kredit": "sks",
    "satuan kredit": "sks",

    # Variasi emosional
    "capek": "stress",
    "cape": "stress",
    "lelah": "stress",
    "pusing": "stress",
    "mumet": "stress",
    "burnout": "stress",

    # Variasi nilai
    "njilai": "nilai",
    "score": "nilai",
    "skor": "nilai",
    "marks": "nilai",

    # Variasi belajar
    "study": "belajar",
    "studi": "belajar",
    "ngampus": "kuliah",

    # Variasi karir
    "career": "karir",
    "kerjaan": "kerja",
    "profesi": "karir",
    "pekerjaan": "kerja",
    "lowongan": "kerja",
    "job": "kerja",

    # Variasi beasiswa
    "scholarship": "beasiswa",

    # Variasi lainnya
    "do": "drop out",
    "dropout": "drop out",
    "keluar": "drop out",
    "berhenti": "drop out",
    "skripsi": "tugas akhir",
    "thesis": "tugas akhir",
    "ta": "tugas akhir",
}


# ── Career Options per Jurusan ────────────────────────────────────────────────
# Dipakai oleh Planner step goal_career untuk menampilkan opsi yang relevan

CAREER_OPTIONS_BY_FIELD = {
    "teknik_informatika": [
        {"id": 1, "label": "💻 Software Engineer"},
        {"id": 2, "label": "📊 Data Scientist / Analyst"},
        {"id": 3, "label": "🔒 Cybersecurity Specialist"},
        {"id": 4, "label": "📱 Mobile / Frontend Developer"},
        {"id": 5, "label": "☁️ Cloud / DevOps Engineer"},
    ],
    "sistem_informasi": [
        {"id": 1, "label": "💻 IT Consultant"},
        {"id": 2, "label": "📊 Business Analyst"},
        {"id": 3, "label": "🔧 Systems Analyst"},
        {"id": 4, "label": "📱 Product Manager"},
        {"id": 5, "label": "🗄️ Database Administrator"},
    ],
    "manajemen": [
        {"id": 1, "label": "📈 Management Trainee"},
        {"id": 2, "label": "💼 Business Development"},
        {"id": 3, "label": "📊 Marketing Manager"},
        {"id": 4, "label": "🏦 Financial Analyst"},
        {"id": 5, "label": "👥 HR Manager"},
    ],
    "akuntansi": [
        {"id": 1, "label": "📋 Auditor (KAP)"},
        {"id": 2, "label": "💰 Tax Consultant"},
        {"id": 3, "label": "🏦 Financial Controller"},
        {"id": 4, "label": "📊 Management Accountant"},
        {"id": 5, "label": "🔍 Forensic Accountant"},
    ],
    "hukum": [
        {"id": 1, "label": "⚖️ Advokat / Pengacara"},
        {"id": 2, "label": "🏛️ Notaris / PPAT"},
        {"id": 3, "label": "🔍 Legal Counsel (In-house)"},
        {"id": 4, "label": "👨‍⚖️ Hakim / Jaksa"},
        {"id": 5, "label": "📜 Konsultan Hukum Bisnis"},
    ],
    "kedokteran": [
        {"id": 1, "label": "🏥 Dokter Umum"},
        {"id": 2, "label": "🔬 Dokter Spesialis"},
        {"id": 3, "label": "🧪 Peneliti Biomedis"},
        {"id": 4, "label": "🏢 Healthcare Management"},
        {"id": 5, "label": "💊 Industri Farmasi"},
    ],
    "psikologi": [
        {"id": 1, "label": "🧠 Psikolog Klinis"},
        {"id": 2, "label": "👥 HR / Organizational Development"},
        {"id": 3, "label": "📊 UX Researcher"},
        {"id": 4, "label": "🏫 Konselor Pendidikan"},
        {"id": 5, "label": "🔬 Peneliti Psikologi"},
    ],
    "teknik_sipil": [
        {"id": 1, "label": "🏗️ Project Manager Konstruksi"},
        {"id": 2, "label": "📐 Structural Engineer"},
        {"id": 3, "label": "🌊 Water Resources Engineer"},
        {"id": 4, "label": "🛣️ Transportation Engineer"},
        {"id": 5, "label": "🏢 Quantity Surveyor"},
    ],
    "default": [
        {"id": 1, "label": "💼 Profesional di Bidang Studi"},
        {"id": 2, "label": "📊 Analyst / Consultant"},
        {"id": 3, "label": "👥 Management Trainee"},
        {"id": 4, "label": "🎓 Akademisi / Peneliti"},
        {"id": 5, "label": "🚀 Entrepreneur"},
    ],
}

# Mapping jurusan input → key di CAREER_OPTIONS_BY_FIELD
JURUSAN_ALIASES = {
    "teknik informatika": "teknik_informatika",
    "informatika": "teknik_informatika",
    "ilmu komputer": "teknik_informatika",
    "computer science": "teknik_informatika",
    "ti": "teknik_informatika",
    "if": "teknik_informatika",
    "sistem informasi": "sistem_informasi",
    "si": "sistem_informasi",
    "manajemen": "manajemen",
    "management": "manajemen",
    "akuntansi": "akuntansi",
    "accounting": "akuntansi",
    "hukum": "hukum",
    "ilmu hukum": "hukum",
    "law": "hukum",
    "kedokteran": "kedokteran",
    "fk": "kedokteran",
    "psikologi": "psikologi",
    "teknik sipil": "teknik_sipil",
    "sipil": "teknik_sipil",
    "civil engineering": "teknik_sipil",
}


def get_career_options(jurusan: str) -> list:
    """
    Mendapatkan career options yang relevan berdasarkan jurusan.
    
    Args:
        jurusan: Nama jurusan (case-insensitive)
    
    Returns:
        List of career option dicts
    """
    jurusan_lower = jurusan.lower().strip()
    field_key = JURUSAN_ALIASES.get(jurusan_lower, None)

    if not field_key:
        # Coba partial match
        for alias, key in JURUSAN_ALIASES.items():
            if alias in jurusan_lower or jurusan_lower in alias:
                field_key = key
                break

    if not field_key:
        field_key = "default"

    return CAREER_OPTIONS_BY_FIELD.get(field_key, CAREER_OPTIONS_BY_FIELD["default"])


# ── Version Info ──────────────────────────────────────────────────────────────

VERSION = "2.1"
VERSION_DATE = "2026-02-18"
REPOSITORY = "academic_rag_project"
AUTHOR = "arah.ai Engineering Team"
