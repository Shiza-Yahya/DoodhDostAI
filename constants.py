""" Dec 2026 Sindh/Pakistan (PBS/Mandi) dairy benchmarks ."""
from pathlib import Path

ROOT = Path(__file__).parent
DATA_PATH = ROOT / "data.csv"

# data.csv columns (Member 2 owns the file, everyone relies on these names)
COLUMNS = [
    "date", "animal", "species", "morning_litres", "evening_litres",
    "litres", "fat_percent", "temp_c"
]
ANIMALS = ["Rani", "Gori", "Heera"]

# Early-warning rule (PRD Feature 2)
DROP_THRESHOLD = 0.12          # 12% or more below the animal's own baseline

# Fair milk rate (PRD FR-4) — Dec 2026 PBS/Mandi benchmark
# 6.0% fat at 8.5% SNF -> Rs 210/L; 6.8% fat -> Rs 238/L (before SNF bonus)
FAT_RS_PER_POINT = 35.0        # Rs per litre per 1% fat
SNF_BASE = 8.5                 # SNF % that earns no bonus/penalty
SNF_RS_PER_POINT = 10.0        # Rs per litre per 1% SNF above/below base
DEFAULT_SNF = 8.5
DEFAULT_MIDDLEMAN_RATE = 185.0 # Flat Rs/L offered by dodhi

# Feed items (PRD Feature 3) — illustrative Dec 2026 Sindh market prices in Rs/kg
FEED_ITEMS = {
    "green_fodder": {"ur": "سبز چارہ", "en": "Green fodder (Berseem/Sadabahar)", "price": 8.0},
    "straw":        {"ur": "توڑی / بھوسہ", "en": "Wheat straw (Toori/Bhusa)",       "price": 30.0},
    "wanda":        {"ur": "ونڈا",        "en": "Dairy wanda",                      "price": 120.0},
    "khal":         {"ur": "کھل بنولہ",   "en": "Banola khal",                      "price": 110.0},
    "mineral":      {"ur": "منرل مکس",    "en": "Mineral mix",                      "price": 250.0},
}

# Ration rules (kg/day): fixed items per animal, concentrates per litre of milk
FEED_FIXED_KG = {"green_fodder": 20.0, "straw": 4.0, "mineral": 0.05}
FEED_PER_LITRE_KG = {"wanda": 0.35, "khal": 0.15}
MIN_CONCENTRATE_SHARE = 0.5    # never cut wanda/khal below 50% when budget is tight

# Veterinary safety guardrail (PRD section 5): show on EVERY health alert/advice
VET_DISCLAIMER_UR = (
    "⚠️ بخار، تھن کی سوجن یا دودھ میں کوئی غیر معمولی تبدیلی ہو تو "
    "فوراً مستند ویٹرنری ڈاکٹر سے رجوع کریں۔"
)
VET_DISCLAIMER_EN = (
    "⚠️ For fever, udder swelling or abnormal milk, consult a "
    "certified veterinarian immediately."
)
