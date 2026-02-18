# ==============================================================================
# KNOWLEDGE INJECTION FRAGMENTS
# ==============================================================================
#
# Token-efficient knowledge injection system.
# Fragments di-inject HANYA saat topik relevan terdeteksi.
#
# STRATEGI:
# - Setiap fragment ~100-300 token
# - Max 2 fragments per request (configurable via config.MAX_KNOWLEDGE_FRAGMENTS)
# - Lebih hemat vs embed semua ke system prompt (~2000+ token)
#
# IMPROVEMENT v2.1:
# - Synonym-aware matching via config.SYNONYM_MAP
# - Regex pattern matching for flexible triggers
# - Priority-based selection when multiple matches
# ==============================================================================

import re
from typing import List

from .config import (
    logger,
    MAX_KNOWLEDGE_FRAGMENTS,
    SYNONYM_MAP,
    FUZZY_MATCH_THRESHOLD,
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KNOWLEDGE 1: Sistem Penilaian Akademik Indonesia
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KNOWLEDGE_GRADING_SYSTEM = """
━━━━ INJECTED KNOWLEDGE: SISTEM PENILAIAN AKADEMIK INDONESIA ━━━━

┌─────────────────────────────────────────────────────────────────┐
│  KONVERSI NILAI STANDAR (Permendikbud 49/2014 dengan variasi)  │
├──────────┬─────────────┬──────────────────────────────────────-─┤
│  Huruf   │  Bobot      │  Rentang Umum                         │
├──────────┼─────────────┼─────────────────────────────────────-──┤
│  A       │  4.00       │  85-100 atau 80-100 (varies)          │
│  A-      │  3.75       │  80-84                                │
│  B+      │  3.50       │  75-79                                │
│  B       │  3.00       │  70-74 atau 70-79 (condensed)         │
│  B-      │  2.75       │  65-69                                │
│  C+      │  2.50       │  60-64                                │
│  C       │  2.00       │  55-59 atau 55-69 (condensed)         │
│  D       │  1.00       │  40-54 atau 50-54                     │
│  E       │  0.00       │  < 40 atau < 50                       │
└──────────┴─────────────┴───────────────────────────────────────-┘

CATATAN PENTING:
• Setiap kampus BISA punya variasi → cek dengan dokumen user
• Beberapa kampus tidak pakai A-, B+, dll (hanya A, B, C, D, E)
• Nilai D biasanya = lulus tapi tidak dihitung untuk MK prasyarat
• Nilai E = tidak lulus, wajib mengulang jika MK wajib

FORMULA IPK/IPS:
IPK = Σ(Bobot_nilai × SKS) / Σ(SKS_total)
IPS = sama tapi hanya untuk semester berjalan

KATEGORI IPK:
• ≥ 3.50: Cum Laude class
• 3.00-3.49: Baik
• 2.50-2.99: Cukup
• < 2.50: Perlu perhatian (beberapa kampus ada batas DO)
"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KNOWLEDGE 2: Struktur SKS dan Beban Studi
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KNOWLEDGE_SKS_SYSTEM = """
━━━━ INJECTED KNOWLEDGE: SISTEM SKS INDONESIA ━━━━

┌─────────────────────────────────────────────────────────────────┐
│  REGULASI SKS STANDAR                                           │
├─────────────────────────────────────────────────────────────────┤
│  1 SKS = 50 menit perkuliahan + 60 menit belajar mandiri +      │
│          60 menit tugas terstruktur (per minggu)                │
│                                                                  │
│  Beban maksimal: 24 SKS/semester (untuk IPK ≥ 3.00)             │
│  Beban minimal: 12 SKS/semester (untuk status aktif)            │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  RUMUS BEBAN MAKSIMAL (BERDASARKAN IPS)                         │
├──────────────┬──────────────────────────────────────────────────┤
│  IPS         │  Maks SKS yang Bisa Diambil                      │
├──────────────┼──────────────────────────────────────────────────┤
│  ≥ 3.00      │  24 SKS                                          │
│  2.50-2.99   │  21 SKS                                          │
│  2.00-2.49   │  18 SKS                                          │
│  1.50-1.99   │  15 SKS                                          │
│  < 1.50      │  12 SKS                                          │
└──────────────┴──────────────────────────────────────────────────┘

CATATAN:
• Semester 1 biasanya paket kurikulum (tidak pilih sendiri)
• Mahasiswa cuti tetap harus mengulang SKS sesuai ketentuan
• Beberapa prodi punya batas unik (cek dokumen user)

REKOMENDASI BEBAN:
• Mahasiswa yang kerja part-time → pertimbangkan 15-18 SKS
• Mahasiswa yang fokus organisasi → jangan full load
• Semester dengan MK berat → kurangi jumlah MK
"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KNOWLEDGE 3: Prasyarat dan Alur Kurikulum
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KNOWLEDGE_PREREQUISITES = """
━━━━ INJECTED KNOWLEDGE: SISTEM PRASYARAT KURIKULUM ━━━━

┌─────────────────────────────────────────────────────────────────┐
│  JENIS PRASYARAT                                                │
├─────────────────────────────────────────────────────────────────┤
│  1. PRASYARAT MUTLAK (prerequisite)                             │
│     Harus LULUS (≥ nilai D atau C, varies) sebelum ambil MK    │
│     Contoh: Kalkulus 1 → Kalkulus 2                            │
│                                                                  │
│  2. PRASYARAT BERBARENGAN (co-requisite)                        │
│     Boleh diambil bersamaan dalam semester yang sama            │
│     Contoh: Fisika 1 + Praktikum Fisika 1                       │
│                                                                  │
│  3. PRASYARAT LUNAK (recommended)                               │
│     Disarankan tapi tidak wajib                                 │
│     Contoh: Bahasa Inggris sebelum Technical Writing            │
│                                                                  │
│  4. PRASYARAT SEMESTER (semester standing)                      │
│     Hanya bisa diambil setelah semester tertentu                │
│     Contoh: Skripsi/TA hanya untuk semester 7+                  │
└─────────────────────────────────────────────────────────────────┘

ATURAN UMUM:
• Nilai D di MK prasyarat: cek aturan kampus (ada yang terima, ada yang tidak)
• Mengulang MK prasyarat: MK lanjutan harus diulang juga? (cek kampus)
• Jalur kritis: MK dengan chain prasyarat panjang harus diprioritaskan

TIPS PLANNER:
• Identifikasi jalur kritis di awal semester
• Jangan tunda MK prasyarat — bisa delay kelulusan
• Kalau nilai C di MK prasyarat, pertimbangkan perbaiki sebelum lanjut
"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KNOWLEDGE 4: Grade Rescue Strategies
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KNOWLEDGE_GRADE_RESCUE = """
━━━━ INJECTED KNOWLEDGE: STRATEGI PENYELAMATAN NILAI ━━━━

┌─────────────────────────────────────────────────────────────────┐
│  OPSI 1: MAKSIMALKAN SISA KOMPONEN                              │
├─────────────────────────────────────────────────────────────────┤
│  Jika UTS jelek tapi UAS belum:                                 │
│  • Hitung nilai UAS yang dibutuhkan untuk target               │
│  • Fokuskan effort ke komponen dengan bobot terbesar           │
│  • Jangan lupakan nilai tugas/quiz yang bisa membantu          │
│                                                                  │
│  Rumus: Target = (Target_final - Current_weighted) / Remaining  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  OPSI 2: UJIAN REMEDIAL (jika tersedia)                         │
├─────────────────────────────────────────────────────────────────┤
│  • Tidak semua kampus/dosen menyediakan                         │
│  • Biasanya ada cap nilai maksimal (misal: nilai remedial maks C)│
│  • Tanya dosen langsung tentang kebijakan                       │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  OPSI 3: MENGULANG MATA KULIAH (retake)                         │
├─────────────────────────────────────────────────────────────────┤
│  • Nilai lama tetap di transkrip tapi tidak dihitung            │
│  • IPK dihitung dari nilai terbaru                              │
│  • Biaya: waktu + uang (jika per-SKS)                           │
│  • Pertimbangkan: apakah worth it vs fokus MK lain?             │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  OPSI 4: WITHDRAWAL (W)                                         │
├─────────────────────────────────────────────────────────────────┤
│  • Drop MK sebelum deadline W                                    │
│  • Muncul di transkrip sebagai W (tidak dihitung IPK)           │
│  • Deadline biasanya minggu ke-8 sampai ke-12                   │
│  • Pertimbangkan jika hampir pasti gagal + ada deadline         │
└─────────────────────────────────────────────────────────────────┘

KEPUTUSAN FLOWCHART:
1. Apakah masih bisa selamat dengan usaha realistis? → Opsi 1
2. Apakah remedial tersedia? → Opsi 2
3. Apakah MK ini kritikal (prasyarat, wajib)? → Opsi 3
4. Apakah sudah terlalu telat dan tidak kritikal? → Opsi 4
"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KNOWLEDGE 5: Strategi Belajar per Jenis Mata Kuliah
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KNOWLEDGE_STUDY_STRATEGIES = """
━━━━ INJECTED KNOWLEDGE: STRATEGI BELAJAR BERBASIS BUKTI ━━━━

┌─────────────────────────────────────────────────────────────────┐
│  UNTUK MK TEORI (Hafalan Konsep)                                │
├─────────────────────────────────────────────────────────────────┤
│  1. ACTIVE RECALL: Tutup buku, coba ingat tanpa melihat        │
│  2. SPACED REPETITION: Review di interval yang makin panjang   │
│     (1 hari → 3 hari → 1 minggu → 2 minggu)                    │
│  3. ELABORATIVE INTERROGATION: Tanya "kenapa" dan "bagaimana"  │
│  4. INTERLEAVING: Campur topik berbeda, jangan blok satu topik │
│  5. TEACH IT: Jelaskan ke orang lain (atau ke diri sendiri)    │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  UNTUK MK HITUNGAN (Matematika, Fisika, dll)                    │
├─────────────────────────────────────────────────────────────────┤
│  1. DELIBERATE PRACTICE: Kerjakan banyak soal yang bervariasi  │
│  2. ERROR ANALYSIS: Review setiap kesalahan, pahami kenapa salah│
│  3. WORKED EXAMPLES: Pelajari solusi langkah demi langkah      │
│  4. FORMULA DERIVATION: Pahami dari mana rumus datang           │
│  5. SOAL TAHUN LALU: Pattern recognition untuk tipe soal       │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  UNTUK MK PRAKTIK (Coding, Lab, Workshop)                       │
├─────────────────────────────────────────────────────────────────┤
│  1. HANDS-ON FIRST: Coba dulu, baca teori setelah stuck        │
│  2. DEBUGGING AS LEARNING: Error adalah feedback, bukan failure │
│  3. INCREMENTAL BUILDING: Pecah project jadi bagian kecil      │
│  4. CODE REVIEW: Baca kode orang lain untuk pola baru          │
│  5. RUBBER DUCK: Jelaskan masalahmu ke objek mati              │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  UNTUK MK ESSAY/ARGUMENTASI                                     │
├─────────────────────────────────────────────────────────────────┤
│  1. THESIS FIRST: Tentukan argumen utama sebelum menulis        │
│  2. EVIDENCE GATHERING: Kumpulkan bukti sebelum draft           │
│  3. OUTLINE SKELETON: Buat kerangka sebelum isi                 │
│  4. REVERSE OUTLINE: Baca paper, ekstrak struktur               │
│  5. PEER REVIEW: Minta feedback sebelum final                   │
└─────────────────────────────────────────────────────────────────┘

METODE DENGAN BUKTI ILMIAH TERKUAT (Dunlosky et al., 2013):
⭐ Practice Testing (Active Recall)
⭐ Distributed Practice (Spaced Repetition)
☆ Elaborative Interrogation
☆ Self-Explanation
△ Summarization (less effective than above)
✗ Re-reading (minimal benefit)
✗ Highlighting (feels productive, isn't)
"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KNOWLEDGE 6: Time Management untuk Mahasiswa
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KNOWLEDGE_TIME_MANAGEMENT = """
━━━━ INJECTED KNOWLEDGE: TIME MANAGEMENT AKADEMIK ━━━━

┌─────────────────────────────────────────────────────────────────┐
│  PRINSIP DASAR                                                  │
├─────────────────────────────────────────────────────────────────┤
│  1. PARKINSON'S LAW: Tugas expand untuk mengisi waktu tersedia │
│     → Set deadline artificial yang lebih ketat                  │
│                                                                  │
│  2. PARETO PRINCIPLE: 20% effort → 80% hasil                    │
│     → Identifikasi aktivitas high-impact, prioritaskan          │
│                                                                  │
│  3. ATTENTION RESIDUE: Multitasking itu mitos                   │
│     → Single-task dengan time blocks                            │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  TEKNIK YANG PROVEN                                             │
├─────────────────────────────────────────────────────────────────┤
│  POMODORO TECHNIQUE:                                            │
│  25 menit fokus → 5 menit break → repeat 4x → break panjang    │
│  Bagus untuk: tugas yang bikin procrastinate                    │
│                                                                  │
│  TIME BLOCKING:                                                  │
│  Alokasikan jam spesifik untuk tipe aktivitas                   │
│  Contoh: Senin 14:00-16:00 = Deep study time (no distraction)   │
│  Bagus untuk: menghindari reactive scheduling                   │
│                                                                  │
│  2-MINUTE RULE:                                                  │
│  Kalau bisa selesai < 2 menit, kerjakan langsung                │
│  Bagus untuk: small tasks yang menumpuk                         │
│                                                                  │
│  EAT THE FROG:                                                   │
│  Kerjakan tugas paling berat/tidak enak di pagi hari            │
│  Bagus untuk: menghindari procrastination                       │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  TEMPLATE JADWAL MINGGUAN                                       │
├─────────────────────────────────────────────────────────────────┤
│  PAGI (peak focus): Deep work — MK yang butuh fokus tinggi     │
│  SIANG: Kuliah, meeting, collaborative work                     │
│  SORE: Review materi hari ini, tugas ringan                     │
│  MALAM: Relaxation + light review (jangan overwork)             │
│  1 HARI/MINGGU: Complete rest (recovery itu penting)            │
└─────────────────────────────────────────────────────────────────┘

ANTI-PROCRASTINATION:
• Break tugas besar jadi "next actionable step"
• Buat starting ritual (misal: buka laptop → play focus playlist)
• Remove friction (siapkan workspace sebelumnya)
• Accountability (kasih tahu teman deadlinemu)
"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KNOWLEDGE 7: Karir dan Jalur Profesional
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KNOWLEDGE_CAREER_PATHS = """
━━━━ INJECTED KNOWLEDGE: PERSIAPAN KARIR UNTUK MAHASISWA ━━━━

┌─────────────────────────────────────────────────────────────────┐
│  TIMELINE PERSIAPAN KARIR                                       │
├─────────────────────────────────────────────────────────────────┤
│  SEMESTER 1-2: Eksplorasi                                       │
│  • Ikut UKM untuk soft skills                                   │
│  • Explore berbagai bidang dalam jurusanmu                      │
│  • Mulai bangun LinkedIn                                        │
│                                                                  │
│  SEMESTER 3-4: Foundation                                       │
│  • Ambil MK yang relevan dengan minat karir                     │
│  • Mulai personal projects / portfolio                          │
│  • Ikut kompetisi atau hackathon                                │
│                                                                  │
│  SEMESTER 5-6: Experience                                       │
│  • WAJIB magang/KP (minimal 1x)                                 │
│  • Networking dengan alumni dan profesional                     │
│  • Mulai apply internship di target company                     │
│                                                                  │
│  SEMESTER 7-8: Transition                                       │
│  • Fokus skripsi sambil job hunt                                │
│  • Konversi internship ke full-time offer                       │
│  • Prepare untuk interview (behavioral + technical)             │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  SKILLS YANG DICARI INDUSTRI (selain skill teknis)              │
├─────────────────────────────────────────────────────────────────┤
│  1. COMMUNICATION: Bisa menyampaikan ide dengan jelas           │
│  2. PROBLEM-SOLVING: Pendekatan sistematis ke masalah           │
│  3. TEAMWORK: Kolaborasi dalam tim yang beragam                 │
│  4. ADAPTABILITY: Belajar hal baru dengan cepat                 │
│  5. INITIATIVE: Proaktif, tidak menunggu disuruh                │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  MEMBANGUN PORTFOLIO                                            │
├─────────────────────────────────────────────────────────────────┤
│  TECH: GitHub projects, personal website, contributions         │
│  BUSINESS: Case studies, consulting projects, analytics         │
│  CREATIVE: Behance, Dribbble, personal brand                    │
│  RESEARCH: Publications, thesis, conference papers              │
│                                                                  │
│  KUALITAS > KUANTITAS: 3 project bagus > 10 project asal       │
└─────────────────────────────────────────────────────────────────┘

TIPS MAGANG:
• Mulai apply 3-4 bulan sebelum mulai magang
• Sesuaikan CV untuk setiap posisi (bukan generic)
• Follow up aplikasi dengan polite reminder
• Treat magang seperti job interview yang panjang
"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KNOWLEDGE 8: Studi Lanjut dan Beasiswa
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KNOWLEDGE_FURTHER_STUDY = """
━━━━ INJECTED KNOWLEDGE: STUDI LANJUT DAN BEASISWA ━━━━

┌─────────────────────────────────────────────────────────────────┐
│  JALUR PENDIDIKAN LANJUT                                        │
├─────────────────────────────────────────────────────────────────┤
│  S2 (MAGISTER):                                                  │
│  • Durasi: 1.5-2 tahun (penuh waktu)                            │
│  • Tujuan: Spesialisasi atau transisi karir                     │
│  • Kapan: Setelah 0-3 tahun pengalaman kerja (optimal)          │
│                                                                  │
│  S3 (DOKTOR):                                                    │
│  • Durasi: 3-5 tahun                                             │
│  • Tujuan: Riset independen, karir akademik/research            │
│  • Kapan: Setelah S2 atau langsung (tergantung negara/prodi)    │
│                                                                  │
│  PROFESI (PPDS, PPAI, dsb):                                      │
│  • Durasi: 2-5 tahun                                             │
│  • Wajib untuk praktisi medis dan beberapa profesi              │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  BEASISWA POPULER UNTUK MAHASISWA INDONESIA                     │
├─────────────────────────────────────────────────────────────────┤
│  DALAM NEGERI:                                                   │
│  • LPDP (lengkap, kompetitif)                                    │
│  • Beasiswa Unggulan Kemendikbud                                 │
│  • Beasiswa kampus masing-masing                                 │
│                                                                  │
│  LUAR NEGERI:                                                    │
│  • Fulbright (US)                                                │
│  • Chevening (UK)                                                │
│  • AAS/Australia Awards (Australia)                              │
│  • DAAD (Jerman)                                                 │
│  • MEXT (Jepang)                                                 │
│  • GKS (Korea)                                                   │
│  • CSC (China)                                                   │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  PERSIAPAN UMUM                                                  │
├─────────────────────────────────────────────────────────────────┤
│  1. IPK kompetitif (semakin tinggi semakin baik)                │
│  2. IELTS/TOEFL score (biasanya min. 6.5/550)                   │
│  3. Pengalaman relevan (riset, kerja, organisasi)               │
│  4. Statement of Purpose yang compelling                        │
│  5. Letters of Recommendation dari dosen yang kenal baik        │
│  6. Publikasi/conference (untuk PhD)                            │
└─────────────────────────────────────────────────────────────────┘

TIMELINE APLIKASI:
• Mulai persiapan: 12-18 bulan sebelum rencana berangkat
• Tes bahasa: 6-12 bulan sebelum deadline
• Submit aplikasi: 6-9 bulan sebelum semester mulai
• Jangan apply ke 1 tempat saja — aim for 5-10
"""


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KNOWLEDGE FRAGMENTS REGISTRY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

KNOWLEDGE_FRAGMENTS_REGISTRY = {
    "grading": {
        "fragment": KNOWLEDGE_GRADING_SYSTEM,
        "triggers": ["nilai", "grade", "ipk", "ips", "bobot", "huruf mutu",
                      "indeks prestasi", "cum laude", "transkrip"],
        "regex_patterns": [
            r"\bipk\b", r"\bips\b", r"\bgpa\b",
            r"nilai\s*(saya|ku|gue|gw)",
            r"(dapat|dapet|bisa)\s*(nilai\s*)?[A-E][\+\-]?",
        ],
        "priority": 1,
    },
    "sks": {
        "fragment": KNOWLEDGE_SKS_SYSTEM,
        "triggers": ["sks", "beban", "jumlah mata kuliah", "full load",
                      "part time", "maksimal sks", "minimal sks"],
        "regex_patterns": [
            r"\bsks\b", r"\d+\s*sks",
            r"berapa\s*(maks|min|banyak)\s*(mata\s*kuliah|mk)",
        ],
        "priority": 2,
    },
    "prerequisites": {
        "fragment": KNOWLEDGE_PREREQUISITES,
        "triggers": ["prasyarat", "prerequisite", "urutan", "jalur",
                      "harus lulus dulu", "co-requisite"],
        "regex_patterns": [
            r"prasyarat", r"prerequisite",
            r"harus\s*(lulus|ambil)\s*dulu",
            r"urutan\s*(mata\s*kuliah|mk|kurikulum)",
        ],
        "priority": 3,
    },
    "grade_rescue": {
        "fragment": KNOWLEDGE_GRADE_RESCUE,
        "triggers": ["nilai jelek", "menyelamatkan", "remedial", "perbaikan",
                      "mengulang", "withdrawal", "drop", "tidak lulus"],
        "regex_patterns": [
            r"nilai\s*(jelek|buruk|rendah|ancur|hancur)",
            r"(remedi|remedial|perbaik|ulang)\s*(nilai|mk|mata)",
            r"\b(drop|wd|withdrawal)\b",
            r"(gimana|bagaimana|bisa)\s*(selamat|perbaik)",
        ],
        "priority": 1,
    },
    "study_strategies": {
        "fragment": KNOWLEDGE_STUDY_STRATEGIES,
        "triggers": ["cara belajar", "strategi", "tips", "teknik", "efektif",
                      "sulit", "pomodoro", "active recall", "spaced repetition"],
        "regex_patterns": [
            r"(cara|gimana|bagaimana)\s*(belajar|studi)",
            r"(tips|strategi|teknik)\s*(belajar|studi|ujian)",
            r"(susah|sulit|gabisa|ga bisa)\s*(paham|ngerti|belajar)",
        ],
        "priority": 2,
    },
    "time_management": {
        "fragment": KNOWLEDGE_TIME_MANAGEMENT,
        "triggers": ["waktu", "jadwal", "time management", "sibuk",
                      "overwhelmed", "deadline", "procrastinasi"],
        "regex_patterns": [
            r"(atur|manage|manajemen)\s*waktu",
            r"(sibuk|overwhelm|kewalahan|ga sempat|gak sempet)",
            r"(deadline|tenggat)\s*(dekat|mepet|besok)",
            r"procrastin",
        ],
        "priority": 2,
    },
    "career": {
        "fragment": KNOWLEDGE_CAREER_PATHS,
        "triggers": ["kerja", "karir", "magang", "internship", "skills",
                      "perusahaan", "gaji", "interview", "cv", "portfolio"],
        "regex_patterns": [
            r"(karir|karier|career)", r"(magang|internship|kp)\b",
            r"(cari|mau|pengen)\s*(kerja|kerjaan|job)",
            r"(cv|resume|portfolio)\b",
        ],
        "priority": 3,
    },
    "further_study": {
        "fragment": KNOWLEDGE_FURTHER_STUDY,
        "triggers": ["s2", "master", "phd", "beasiswa", "lpdp", "luar negeri",
                      "scholarship", "fulbright", "ielts", "toefl"],
        "regex_patterns": [
            r"\b(s2|s3|magister|master|phd|doktor)\b",
            r"(beasiswa|scholarship)\b",
            r"\b(lpdp|fulbright|chevening|daad|mext|ielts|toefl)\b",
        ],
        "priority": 3,
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# IMPROVED MATCHING FUNCTION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def _expand_synonyms(text: str) -> str:
    """
    Expand slang/synonyms in user input to canonical forms.
    Uses SYNONYM_MAP from config.py.

    Example: "gimana caranya" → "gimana bagaimana caranya"
    """
    expanded = text.lower()
    for slang, canonical in SYNONYM_MAP.items():
        if slang in expanded:
            expanded = expanded + " " + canonical
    return expanded


def _match_triggers(text: str, triggers: list) -> bool:
    """Direct substring match against trigger keywords."""
    for trigger in triggers:
        if trigger in text:
            return True
    return False


def _match_regex(text: str, patterns: list) -> bool:
    """Regex pattern match against user input."""
    for pattern in patterns:
        try:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        except re.error:
            logger.warning(f"Invalid regex pattern: {pattern}")
    return False


def get_relevant_knowledge_fragments(
    user_input: str,
    max_fragments: int = None,
) -> List[str]:
    """
    Analisis user input dan return knowledge fragments yang relevan.

    IMPROVEMENT v2.1:
    - Synonym expansion (slang mahasiswa Indonesia → canonical)
    - Regex pattern matching (lebih fleksibel dari substring)
    - Multi-level matching: trigger OR regex = match

    Args:
        user_input: Input text dari user
        max_fragments: Maksimal fragment yang di-inject (default: config value)

    Returns:
        List of fragment strings yang relevan, sorted by priority
    """
    if max_fragments is None:
        max_fragments = MAX_KNOWLEDGE_FRAGMENTS

    if not user_input or not user_input.strip():
        return []

    # Expand synonyms for better matching
    expanded_input = _expand_synonyms(user_input)
    matched_fragments = []

    for key, config in KNOWLEDGE_FRAGMENTS_REGISTRY.items():
        # Try direct trigger match first (fast)
        if _match_triggers(expanded_input, config["triggers"]):
            matched_fragments.append({
                "key": key,
                "fragment": config["fragment"],
                "priority": config["priority"],
                "match_type": "trigger",
            })
            continue

        # Try regex match (more flexible)
        regex_patterns = config.get("regex_patterns", [])
        if regex_patterns and _match_regex(expanded_input, regex_patterns):
            matched_fragments.append({
                "key": key,
                "fragment": config["fragment"],
                "priority": config["priority"],
                "match_type": "regex",
            })

    # Sort by priority (lower number = higher priority)
    matched_fragments.sort(key=lambda x: x["priority"])

    logger.debug(
        f"Knowledge matching: input='{user_input[:50]}...' "
        f"matches={[m['key'] for m in matched_fragments]}"
    )

    return [f["fragment"] for f in matched_fragments[:max_fragments]]
