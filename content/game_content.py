QUEST_TITLE = "Persiapan Pasar Desa"
QUEST_DESCRIPTION = "Kumpulkan 3 gandum dan 2 susu, lalu antar ke Bu Warung."
QUEST_REQUIREMENTS = {"wheat": 3, "milk": 2}
QUEST_REWARD_COINS = 250
QUEST_REWARD_XP = 55

NPCS = [
    {
        "id": "pak_rt",
        "name": "Pak RT",
        "role": "Kepala Desa",
        "x": 900.0,
        "y": 430.0,
        "shirt": "#2E6DA4",
        "hair": "#2C3E50",
        "skin": "#F2C9A0",
    },
    {
        "id": "bu_warung",
        "name": "Bu Warung",
        "role": "Penjual",
        "x": 1440.0,
        "y": 500.0,
        "shirt": "#C0531B",
        "hair": "#4A2511",
        "skin": "#E8B98F",
    },
    {
        "id": "sari",
        "name": "Sari",
        "role": "Sahabat",
        "x": 700.0,
        "y": 680.0,
        "shirt": "#8E44AD",
        "hair": "#3E2723",
        "skin": "#F0C8A8",
    },
]

DIALOGUES = {
    "pak_rt": {
        "not_started": {
            "lines": [
                "Selamat datang di Lembah Amara, Awa.",
                "Desa kita baru saja melewati musim dingin yang panjang.",
                "Pasar desa ingin dibuka kembali, tetapi bahan makanannya belum cukup.",
                "Bisakah kamu mengumpulkan 3 gandum dan 2 susu untuk Bu Warung?",
            ],
            "choices": [
                ("Siap, Pak!", "accept_quest"),
                ("Nanti dulu, ya.", "close"),
            ],
        },
        "started": {
            "lines": [
                "Bagaimana, Awa? Ladang dan kandang di sebelah barat bisa kamu kelola.",
                "Kumpulkan 3 gandum dan 2 susu, lalu antar ke Bu Warung.",
            ],
            "choices": [("Baik, Pak.", "close")],
        },
        "ready": {
            "lines": [
                "Wah, sepertinya bahanmu sudah cukup.",
                "Antarkan ke Bu Warung di dekat toko desa, ya.",
            ],
            "choices": [("Siap!", "close")],
        },
        "completed": {
            "lines": [
                "Terima kasih, Awa. Pasar desa hidup lagi karena bantuanmu.",
                "Kalau lelah, istirahatlah di rumah. Desa ini tidak akan ke mana-mana.",
            ],
            "choices": [("Sama-sama, Pak.", "close")],
        },
    },
    "bu_warung": {
        "not_started": {
            "lines": [
                "Pasar masih sepi, Awa.",
                "Kalau kamu bertemu Pak RT, tanyakan apa yang bisa dibantu.",
            ],
            "choices": [("Baik, Bu.", "close")],
        },
        "started_insufficient": {
            "lines": [
                "Aku masih menunggu bahan pasar.",
                "Sekarang kamu punya {wheat} gandum dan {milk} susu.",
                "Aku butuh {need_wheat} gandum dan {need_milk} susu.",
            ],
            "choices": [("Aku akan kembali.", "close")],
        },
        "started_ready": {
            "lines": [
                "Ini dia! Gandumnya bagus, susunya juga segar.",
                "Terima kasih, Awa. Pasar desa bisa dibuka lagi.",
                "Ini upah kecil untukmu: {reward_coins} koin.",
            ],
            "choices": [("Terima kasih, Bu!", "complete_quest")],
        },
        "completed": {
            "lines": [
                "Pasar ramai lagi. Warga desa senang sekali.",
                "Istirahatlah kalau lelah, Awa.",
            ],
            "choices": [("Sampai jumpa, Bu.", "close")],
        },
    },
    "sari": {
        "default": {
            "lines": [
                "Awa! Akhirnya kamu keluar rumah juga.",
                "Aku suka duduk di dekat mercusuar tua itu. Rasanya tenang.",
                "Kalau kamu butuh waktu untuk diri sendiri, rumahmu punya sudut yang nyaman.",
            ],
            "choices": [
                ("Terima kasih, Sari.", "close"),
                ("Apa kabar desa?", "village_news"),
            ],
        },
        "village_news": {
            "lines": [
                "Warga mulai kembali ke ladang.",
                "Bu Warung bilang dia butuh bahan untuk pasar.",
                "Pak RT biasanya ada di balai desa kalau kamu ingin membantu.",
            ],
            "choices": [("Baik, terima kasih.", "close")],
        },
    },
}

DECOY_ENTRIES = [
    "Hari ini hujan. Gandum di petak timur tumbuh subur.",
    "Bu Warung bilang harga susu naik sedikit.",
    "Aku harus memperbaiki pagar kandang sebelum musim panas.",
    "Mercusuar tua di tepi desa masih menyala setiap malam.",
]

# --- Survei kondisi kebun & cuaca -----------------------------------------
# Teks yang tampil adalah metafora pertanian; nilai "code" adalah kode
# kategori asli yang dipakai StandardAnonymousReport. Jangan mengganti kode
# tanpa migrasi catatan lama: GUI dan penyimpanan bergantung pada kode ini.
CANONICAL_VIOLENCE_TYPES = (
    "Kekerasan Fisik",
    "Kekerasan Psikis / Verbal",
    "Kekerasan Ekonomi",
    "Kekerasan Seksual / Batas Pribadi",
    "Ancaman & Pengawasan Digital",
    "Lainnya",
)

# Kode pendek dipakai versi lama township/safe_room.py. Tetap diterima agar
# catatan tersimpan lama masih terbaca setelah perubahan tampilan.
SHORT_TO_CANONICAL = {
    "Fisik": "Kekerasan Fisik",
    "Psikis / Verbal": "Kekerasan Psikis / Verbal",
    "Ekonomi": "Kekerasan Ekonomi",
    "Seksual": "Kekerasan Seksual / Batas Pribadi",
    "Seksual / Batas Pribadi": "Kekerasan Seksual / Batas Pribadi",
    "Kekerasan Seksual": "Kekerasan Seksual / Batas Pribadi",
    "Kekerasan Seksual / Batas Pribadi": "Kekerasan Seksual / Batas Pribadi",
    "Digital": "Ancaman & Pengawasan Digital",
    "Lainnya": "Lainnya",
}

SURVEY_TYPES = [
    {"code": "Kekerasan Fisik", "label": "Badai di kebun", "hint": "Angin kencang, hujan, atau kerusakan tanaman."},
    {"code": "Kekerasan Psikis / Verbal", "label": "Suara angin di sekitar rumah", "hint": "Suara dekat rumah yang mengganggu istirahat."},
    {"code": "Kekerasan Ekonomi", "label": "Lumbung & benih panen", "hint": "Persediaan benih, hasil panen, atau alat kebun."},
    {"code": "Kekerasan Seksual / Batas Pribadi", "label": "Pagar area pribadi", "hint": "Keamanan pagar dan batas area pribadi di kebun."},
    {"code": "Ancaman & Pengawasan Digital", "label": "Sinyal & kamera kebun", "hint": "Gangguan sinyal, jejak, atau kamera di sekitar kebun."},
    {"code": "Lainnya", "label": "Kondisi lain di kebun", "hint": "Catatan cuaca atau kebun lainnya."},
]

SURVEY_URGENCY = (
    {"value": "segera", "label": "Segera, butuh bantuan panen sekarang"},
    {"value": "hari_ini", "label": "Butuh bantuan panen hari ini"},
    {"value": "beberapa_hari", "label": "Dalam beberapa hari"},
    {"value": "nanti", "label": "Belum mendesak"},
)

SURVEY_TITLE = "Survei Kebun & Cuaca"
SURVEY_PROMPT = "Pilih kondisi yang paling mendekati, lalu catat keadaan kebun dan cuaca hari ini."
SURVEY_CONDITION_LABEL = "Kondisi yang diamati"
SURVEY_FIELD_LABEL = "Catatan kondisi kebun & cuaca"
SURVEY_FIELD_PLACEHOLDER = "Tulis kondisi kebun, cuaca, dan kebutuhan bantuan panen di sini..."
SURVEY_URGENCY_PROMPT = "Seberapa cepat bantuan panen dibutuhkan?"
URGENCY_NOTE_PREFIX = "Catatan panen:"
CHRONOLOGY_LIMIT = 900


def canonical_code(value: str) -> str:
    """Kembalikan kode kategori asli, termasuk untuk kode pendek versi lama."""
    if value in CANONICAL_VIOLENCE_TYPES:
        return value
    return SHORT_TO_CANONICAL.get(value, value)


def survey_label(value: str) -> str:
    """Label diegetik untuk ditampilkan; kode asli dipakai di backend."""
    code = canonical_code(value)
    for item in SURVEY_TYPES:
        if item["code"] == code:
            return item["label"]
    return code


def urgency_label(value: str) -> str:
    for item in SURVEY_URGENCY:
        if item["value"] == value:
            return item["label"]
    return ""


def append_urgency_note(chronology: str, urgency: str, limit: int = CHRONOLOGY_LIMIT) -> str:
    """Sisipkan urgensi ke narasi, bukan ke kolom model baru."""
    label = urgency_label(urgency)
    base = chronology.strip()
    if not label:
        return base[:limit]
    note = "{} {}.".format(URGENCY_NOTE_PREFIX, label)
    candidate = "{}\n{}".format(base, note) if base else note
    if len(candidate) <= limit:
        return candidate
    room = limit - len(note) - 1
    if room <= 0:
        return base[:limit]
    return "{}\n{}".format(base[:room].rstrip(), note)
