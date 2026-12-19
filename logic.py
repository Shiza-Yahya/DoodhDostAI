"""PART 2 — Data & Logic (owner: Member 2)
Pure Python/pandas. NO Streamlit, NO AI calls in this file.
Public functions below are the CONTRACT: keep names, arguments and return shapes.
Upgraded with input validation & edge-case guards so the app never crashes.
"""
from math import isclose

import pandas as pd
from constants import (
    DATA_PATH,
    DROP_THRESHOLD,
    FAT_RS_PER_POINT,
    SNF_BASE,
    SNF_RS_PER_POINT,
    DEFAULT_SNF,
    DEFAULT_MIDDLEMAN_RATE,
    FEED_ITEMS,
    FEED_FIXED_KG,
    FEED_PER_LITRE_KG,
    MIN_CONCENTRATE_SHARE,
)


def load_data(path=DATA_PATH, shift_to_today: bool = True) -> pd.DataFrame:
    """Read data.csv. If shift_to_today, dates are moved so the last day == today (demo always 'live')."""
    df = pd.read_csv(path, parse_dates=["date"])
    if df.empty:
        return df
    if shift_to_today and df["date"].notna().any():
        df["date"] += pd.Timestamp.today().normalize() - df["date"].max()
    return df.sort_values(["date", "animal"]).reset_index(drop=True)


def add_entry(df, animal, morning, evening, fat_percent, temp_c, date=None, species=None):
    """Add/replace one animal's record for `date` (default today). Returns a NEW DataFrame."""
    morning_f = float(morning)
    evening_f = float(evening)
    fat_f = float(fat_percent)
    temp_f = float(temp_c)

    if morning_f < 0 or evening_f < 0:
        raise ValueError("Morning and evening milk litres cannot be negative.")
    if not (0.0 <= fat_f <= 15.0):
        raise ValueError("Fat % must be between 0.0 and 15.0.")
    if not (-5.0 <= temp_f <= 60.0):
        raise ValueError("Temperature (°C) must be between -5 and 60.")

    date = pd.Timestamp(date or pd.Timestamp.today()).normalize()
    if species is None:
        known = df.loc[df["animal"] == animal, "species"] if not df.empty and "species" in df.columns else pd.Series(dtype=str)
        species = known.iloc[0] if len(known) else "buffalo"

    df_clean = df[~((df["date"] == date) & (df["animal"] == animal))] if not df.empty else df.copy()
    row = {
        "date": date,
        "animal": str(animal).strip(),
        "species": str(species).strip(),
        "morning_litres": round(morning_f, 2),
        "evening_litres": round(evening_f, 2),
        "litres": round(morning_f + evening_f, 2),
        "fat_percent": round(fat_f, 2),
        "temp_c": round(temp_f, 1),
    }
    return pd.concat([df_clean, pd.DataFrame([row])], ignore_index=True).sort_values(["date", "animal"]).reset_index(drop=True)


def check_yield_drop(df) -> list:
    """Compare each animal's latest entry with the mean of up to 7 prior records.
    Returns [] if no alerts, else a list of dicts:
      {"animal","today_litres","avg_litres","drop_pct","temp_c"}   (drop_pct e.g. 21.8)"""
    if df is None or df.empty:
        return []

    alerts = []
    for animal, g in df.sort_values("date").groupby("animal"):
        if len(g) < 2:
            continue
        today = g.iloc[-1]
        base = float(g.iloc[:-1].tail(7)["litres"].mean())
        if base <= 0:
            continue
        today_l = float(today["litres"])
        drop = (base - today_l) / base
        # Floating-point arithmetic can put an exact 12% drop just below the threshold.
        if drop >= DROP_THRESHOLD or isclose(drop, DROP_THRESHOLD, rel_tol=0.0, abs_tol=1e-12):
            alerts.append({
                "animal": str(animal),
                "today_litres": round(today_l, 1),
                "avg_litres": round(base, 1),
                "drop_pct": round(drop * 100, 1),
                "temp_c": float(today["temp_c"]),
            })
    return alerts


def calc_rate_per_litre(fat_percent, snf_percent=DEFAULT_SNF) -> float:
    """Fair Rs/litre = fat% * FAT_RS_PER_POINT + SNF adjustment."""
    fat_f = max(0.0, float(fat_percent))
    snf_f = max(0.0, float(snf_percent))
    rate = fat_f * FAT_RS_PER_POINT + (snf_f - SNF_BASE) * SNF_RS_PER_POINT
    return round(max(0.0, rate), 2)


def calc_fair_rate(litres, fat_percent, snf_percent=DEFAULT_SNF) -> float:
    """TOTAL fair value in Rs for `litres` of milk. (Agreed contract: litres, fat_percent -> number)"""
    litres_f = max(0.0, float(litres))
    return round(litres_f * calc_rate_per_litre(fat_percent, snf_percent), 2)


def calc_middleman_loss(litres, fat_percent, offered_rate, snf_percent=DEFAULT_SNF) -> dict:
    """Return the shortfall against the Dodhi's offer for one litre, one day, and 30 days."""
    litres_f = max(0.0, float(litres))
    offered_f = max(0.0, float(offered_rate))
    fair_rate = calc_rate_per_litre(fat_percent, snf_percent)
    loss_per_litre = max(0.0, round(fair_rate - offered_f, 2))
    daily_loss = loss_per_litre * litres_f
    return {
        "fair_rate": fair_rate,
        "offered_rate": round(offered_f, 2),
        "loss_per_litre": loss_per_litre,
        "loss_per_day": round(daily_loss, 2),
        "loss_per_month": round(daily_loss * 30, 2),
    }


def estimate_monthly_gain(df, offered_rate=DEFAULT_MIDDLEMAN_RATE) -> float:
    """Dashboard 'money saved this month': fair-rate gain vs the flat middleman rate, from today's farm totals."""
    if df is None or df.empty:
        return 0.0
    today = df[df["date"] == df["date"].max()]
    litres = float(today["litres"].sum())
    if litres <= 0:
        return 0.0
    fat = float((today["litres"] * today["fat_percent"]).sum() / litres)  # litre-weighted fat
    return calc_middleman_loss(litres, fat, offered_rate)["loss_per_month"]


def calc_feed_plan(animal, milk_yield, daily_budget=None) -> dict:
    """Deterministic ration in kg for one animal. Concentrates (wanda, khal) are trimmed (not below
    MIN_CONCENTRATE_SHARE) if daily_budget (Rs) is tight; fodder/minerals are kept.
    If the budget cannot cover the minimum ration, return it with within_budget=False.
    Returns {"animal","milk_yield","items":{key:{"name_ur","name_en","total_kg","morning_kg",
    "evening_kg","cost_rs"}},"total_cost_rs","budget_rs","within_budget"}."""
    yield_f = max(0.0, float(milk_yield))
    budget_f = float(daily_budget) if daily_budget is not None else None

    kg = dict(FEED_FIXED_KG)
    kg.update({k: v * yield_f for k, v in FEED_PER_LITRE_KG.items()})
    cost = lambda k: kg[k] * FEED_ITEMS[k]["price"]
    total = sum(cost(k) for k in kg)

    if budget_f is not None and total > budget_f:
        conc = sum(cost(k) for k in FEED_PER_LITRE_KG)
        room = budget_f - (total - conc)
        scale = min(1.0, max(MIN_CONCENTRATE_SHARE, room / conc if conc else 1.0))
        for k in FEED_PER_LITRE_KG:
            kg[k] *= scale
        total = sum(cost(k) for k in kg)

    items = {}
    for key, amount in kg.items():
        total_kg = round(amount, 6)
        portion_kg = total_kg / 2
        items[key] = {
            "name_ur": FEED_ITEMS[key]["ur"],
            "name_en": FEED_ITEMS[key]["en"],
            "total_kg": total_kg,
            "morning_kg": portion_kg,
            "evening_kg": portion_kg,
            "cost_rs": round(cost(key), 1),
        }
    within_budget = (
        budget_f is None
        or total <= budget_f
        or isclose(total, budget_f, rel_tol=0.0, abs_tol=1e-9)
    )
    return {
        "animal": str(animal),
        "milk_yield": round(yield_f, 1),
        "items": items,
        "total_cost_rs": round(total, 1),
        "budget_rs": budget_f,
        "within_budget": within_budget,
    }
