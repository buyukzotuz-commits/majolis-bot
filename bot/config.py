"""Sozlamalar. Maxfiy kalitlar FAQAT muhit o'zgaruvchilaridan (GitHub Secrets) olinadi."""
import os

# 30 ta manba kanal (Bekzod bergan ro'yxat, 2026-12-20)
SOURCE_CHANNELS = [
    "NajmiddinTURON", "islomjon_ijodi", "IslomAli_shoir", "jontemir_t", "bek_ali_ijodi",
    "FeruzaXayrullayeva", "shahriyor_shavkat", "suhrob_ziyo1", "Mansur_Jumayev",
    "Feruz_Nematullayev", "mehrinoz_abbos", "dadaxonmuhammadiy", "Rahmat_Bobojon",
    "jaloliddinsayid", "Muhammad_Hodiy", "kumush_abdusalomova", "Madina_Norchayeva",
    "Shohsanam_Nishonova", "Muhammad_Siddiq", "Nozima_Habibullayeva", "R_Xojamov",
    "xurshidabdurashid", "zarif_gussa", "Nilufar_Ergasheva", "Bashorat_Otajonova",
    "Masihulloh", "Shodmonqul_SALOM", "Eshqobil_Shukur_ijodi", "eng_suluv_armon",
    "erkinbozorovv",
]

# --- Maxfiy qiymatlar (kodga yozilmaydi!) ---
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
# Bekzodning shaxsiy Telegram chat ID raqami (maqola tasdiqlash uchun)
ADMIN_CHAT_ID = os.environ.get("ADMIN_CHAT_ID", "")
# Kanal: "@kanal_username" yoki "-100..." ko'rinishidagi ID
TARGET_CHANNEL = os.environ.get("TARGET_CHANNEL", "")

# --- Oddiy sozlamalar ---
DRY_RUN = os.environ.get("DRY_RUN", "0") == "1"  # 1 bo'lsa Telegramga hech narsa yuborilmaydi
# Sun'iy rasm (Gemini) Bekzod so'rovi bilan o'chirilgan. Manba postda rasm bo'lsa, o'sha ko'chiriladi.
IMAGES_ENABLED = os.environ.get("IMAGES_ENABLED", "0") == "1"
COPY_SOURCE_PHOTO = os.environ.get("COPY_SOURCE_PHOTO", "1") == "1"
# Yangilangan o'zbek alifbosi (Ö, Ğ, Ş, Ç)
NEW_ALPHABET = os.environ.get("NEW_ALPHABET", "1") == "1"
FIX_TYPOS = os.environ.get("FIX_TYPOS", "1") == "1"  # faqat aniq imlo xatolari tuzatiladi
# Bekzod qoidasi: faqat kanal egasining o'z she'rlari (imzo kanal nomi bilan solishtiriladi)
OWNER_ONLY = os.environ.get("OWNER_ONLY", "1") == "1"
# Tahlil uchun she'rning eng kam hajmi (Bekzod, 2026-12-22: 8 satrli she'r ham bo'ladi, asosiysi mazmuni arzirli bo'lsin)
MIN_ANALYSIS_LINES = int(os.environ.get("MIN_ANALYSIS_LINES", "8"))
MIN_ANALYSIS_CHARS = int(os.environ.get("MIN_ANALYSIS_CHARS", "150"))
ANALYSIS_MAX_DAYS = float(os.environ.get("ANALYSIS_MAX_DAYS", "7"))  # maqola uchun she'r qidirish oynasi (eng ko'pi)
MAX_POST_AGE_DAYS = int(os.environ.get("MAX_POST_AGE_DAYS", "10"))
MIN_QUALITY = int(os.environ.get("MIN_QUALITY", "6"))  # 1..10, bundan past she'r chiqmaydi

# Model nomlari o'zgarib turadi, shuning uchun bir nechta zaxira nom bor.
TEXT_MODELS = [m for m in os.environ.get(
    "GEMINI_TEXT_MODEL", "gemini-3.5-flash,gemini-flash-latest,gemini-3-flash-preview,gemini-flash-lite-latest").split(",") if m]
IMAGE_MODELS = [m for m in os.environ.get(
    "GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image,gemini-nano-banana-2.1,gemini-2.5-flash-image").split(",") if m]

STATE_PATH = os.environ.get("STATE_PATH", os.path.join(os.path.dirname(__file__), "..", "state", "state.json"))
TZ = "Asia/Tashkent"
