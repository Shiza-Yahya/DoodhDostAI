"""
DoodhDost AI - Streamlit UI + integration (Member 3, owner of app.py)

Calls the FROZEN contract from the README:
  ai.py        ask_assistant, get_feed_advice, transcribe_audio, text_to_speech
  logic.py     load_data, add_entry, check_yield_drop, calc_fair_rate,
               calc_feed_plan, calc_middleman_loss, estimate_monthly_gain
  constants.py shared numbers (rates, prices, vet disclaimers)

No maths lives here. The UI only shows what logic.py and ai.py return.
"""
import html
import os

import pandas as pd
import streamlit as st

st.set_page_config(page_title="DoodhDost AI", page_icon="🐄", layout="centered")

from ai import ask_assistant, get_feed_advice, text_to_speech, transcribe_audio
from constants import (
    DEFAULT_MIDDLEMAN_RATE,
    DEFAULT_SNF,
    DROP_THRESHOLD,
    VET_DISCLAIMER_EN,
    VET_DISCLAIMER_UR,
)
from logic import (
    add_entry,
    calc_fair_rate,
    calc_feed_plan,
    calc_middleman_loss,
    check_yield_drop,
    estimate_monthly_gain,
    load_data,
)

# =====================================================================
# UI-only text (not part of the contract)
# =====================================================================
BACKUP_ASSISTANT_UR = (
    "گرمی، بیماری یا خوراک میں تبدیلی سے دودھ کم ہو سکتا ہے۔ "
    "جانور کو ٹھنڈی جگہ اور صاف پانی دیں، تھنوں کو چیک کریں، "
    "اور بخار ہو تو فوراً ڈاکٹر کو دکھائیں۔"
)
BACKUP_FEED_UR = (
    "صبح اور شام آدھا آدھا چارہ، ونڈا اور کھل دیں۔ ہرا چارہ زیادہ رکھیں اور "
    "منرل مکس روزانہ دیں۔ بجٹ کم ہو تو ونڈا اور کھل کم کریں، چارہ اور منرل نہیں۔"
)
CARE_STEPS = [
    (
        "Keep her in cool shade and give clean, cool water often.",
        "جانور کو ٹھنڈی چھاؤں میں رکھیں اور صاف ٹھنڈا پانی بار بار پلائیں۔",
    ),
    (
        "Check the udder for swelling, heat or clots in the milk.",
        "تھنوں کو چیک کریں کہ ان میں سوجن، گرمی یا دودھ میں گلٹیاں تو نہیں۔",
    ),
    (
        "Do not change feed suddenly. Record milk again for the next 24 hours.",
        "خوراک اچانک تبدیل نہ کریں اور اگلے 24 گھنٹے دودھ کا ریکارڈ رکھیں۔",
    ),
]


def call_ai(fn, fallback, *args):
    """Run an ai.py function. Returns (result, used_backup).
    ai.py should never raise, but if it does (or returns empty), use the backup."""
    if st.session_state.get("force_backup"):
        return fallback, True
    try:
        out = fn(*args)
    except Exception:
        return fallback, True
    if out is None or (isinstance(out, str) and not out.strip()):
        return fallback, True
    return out, False


def fair_total(litres, fat, snf):
    try:
        return calc_fair_rate(litres, fat, snf)
    except TypeError:  # in case the frozen signature has no snf argument
        return calc_fair_rate(litres, fat)


def middleman_loss(litres, fat, offer, snf):
    try:
        return calc_middleman_loss(litres, fat, offer, snf)
    except TypeError:
        return calc_middleman_loss(litres, fat, offer)


# =====================================================================
# LOOK & FEEL
# =====================================================================
st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem; max-width: 680px;}
    .hero {background:#1f5f3a; color:#fdfaf0; border-radius:16px;
           padding:18px 20px; margin-bottom:14px;}
    .hero h1 {font-size:1.5rem; margin:0 0 4px 0; color:#fdfaf0;}
    .hero p {margin:0; opacity:.9; font-size:.95rem;}
    .urdu-box {direction:rtl; text-align:right; font-size:1.3rem; line-height:2.1;
               background:#f4f8ee; color:#1b2b1f; border-right:5px solid #1f5f3a;
               border-radius:10px; padding:12px 16px; margin:8px 0; white-space:pre-line;
               font-family:'Noto Nastaliq Urdu','Jameel Noori Nastaleeq',serif;}
    .urdu-q {background:#fff7e0; border-right-color:#d9a400;}
    .urdu-vet {background:#fdeceb; border-right-color:#c0392b; font-size:1.1rem;}
    .stButton > button {width:100%; font-size:1.05rem; padding:.65rem 1rem; border-radius:12px;}
    button[data-baseweb="tab"] {font-size:.95rem;}
    </style>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu&display=swap" rel="stylesheet">
    """,
    unsafe_allow_html=True,
)


def urdu_box(text, kind=""):
    cls = {"q": "urdu-box urdu-q", "vet": "urdu-box urdu-vet"}.get(kind, "urdu-box")
    st.markdown(f'<div class="{cls}">{html.escape(str(text))}</div>', unsafe_allow_html=True)


def backup_note(used):
    if used:
        st.caption("📡 Built-in backup answer (AI offline or not available)")


def vet_disclaimer():
    st.warning(VET_DISCLAIMER_EN)
    urdu_box(VET_DISCLAIMER_UR, "vet")


st.markdown(
    """
    <div class="hero">
      <h1>🐄 DoodhDost AI</h1>
      <p>Catch milk drops early, cut feed cost, get a fair price.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# =====================================================================
# STATE & DATA
# =====================================================================
for key, default in {
    "milk_df": None,
    "chat": [],
    "last_audio_id": None,
    "pending_q": None,
    "explain": {},
    "fair_result": None,
    "force_backup": False,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

if st.session_state.milk_df is None:
    try:
        st.session_state.milk_df = load_data()
    except Exception as e:
        st.error(f"Could not load data.csv: {e}")
        st.stop()

df = st.session_state.milk_df
if df.empty:
    st.warning("data.csv has no records yet.")
    st.stop()

# =====================================================================
# THE 4 TABS
# =====================================================================
tab1, tab2, tab3, tab4 = st.tabs(
    ["📊 Dashboard", "🌾 Feed Planner", "💰 Fair Rate", "🎤 Assistant"]
)

# ---------------------------------------------------------------------
# TAB 1: Dashboard, early warnings, daily entry
# ---------------------------------------------------------------------
with tab1:
    latest = df["date"].max()
    today_df = df[df["date"] == latest]
    milk_today = float(today_df["litres"].sum())
    avg_fat = (
        float((today_df["fat_percent"] * today_df["litres"]).sum() / milk_today)
        if milk_today
        else 0.0
    )
    try:
        alerts = check_yield_drop(df)
    except Exception:
        alerts = []
    try:
        gain = estimate_monthly_gain(df)
    except Exception:
        gain = 0.0

    c1, c2 = st.columns(2)
    c1.metric("Milk today", f"{milk_today:.1f} L")
    c2.metric("Average fat", f"{avg_fat:.1f} %")
    c3, c4 = st.columns(2)
    c3.metric("Active warnings", len(alerts))
    c4.metric("Saved this month (est.)", f"Rs. {gain:,.0f}")
    st.caption(
        f"Savings estimate: fair rate vs a flat Rs. {DEFAULT_MIDDLEMAN_RATE:.0f}/L middleman rate."
    )

    st.subheader("Early warnings")
    st.caption(f"A warning shows when an animal is {DROP_THRESHOLD * 100:.0f}% or more below its own average.")
    if alerts:
        for a in alerts:
            name = a.get("animal", "Animal")
            st.error(
                f"⚠️ **{name}**: milk dropped **{a.get('drop_pct', 0):.0f}%** "
                f"({a.get('today_litres', 0):.1f} L today vs {a.get('avg_litres', 0):.1f} L average)."
            )
            temp = a.get("temp_c")
            if temp is not None:
                if temp >= 35:
                    st.info(f"🌡️ It is {temp:.0f}°C today. Heat stress is a likely cause.")
                else:
                    st.caption(f"Temperature today: {temp:.0f}°C")
            with st.expander(f"What to do for {name}", expanded=True):
                for en, ur in CARE_STEPS:
                    st.markdown(f"**•** {en}")
                    urdu_box(ur)
                vet_disclaimer()
                if st.button("🤖 Ask AI to explain", key=f"explain_btn_{name}"):
                    prompt = (
                        f"{name}'s milk dropped {a.get('drop_pct', 0):.0f}% today "
                        f"({a.get('today_litres', 0):.1f} L vs {a.get('avg_litres', 0):.1f} L average). "
                        f"Temperature is {temp if temp is not None else 'unknown'}°C. "
                        "Explain the likely cause and give 3 simple steps."
                    )
                    with st.spinner("Thinking..."):
                        st.session_state.explain[name] = call_ai(
                            ask_assistant, BACKUP_ASSISTANT_UR, prompt
                        )
                if name in st.session_state.explain:
                    text, used = st.session_state.explain[name]
                    urdu_box(text)
                    backup_note(used)
    else:
        st.success("✅ All animals are producing normally.")

    st.subheader("Last 7 days (litres per animal)")
    recent = df[df["date"] >= latest - pd.Timedelta(days=6)]
    st.line_chart(recent.pivot_table(index="date", columns="animal", values="litres"))

    with st.expander("➕ Add today's milk"):
        a1, a2 = st.columns(2)
        new_animal = a1.selectbox("Animal", sorted(df["animal"].unique()), key="entry_animal")
        new_temp = a2.number_input("Temperature (°C)", -5.0, 55.0, 25.0, 1.0, key="entry_temp")
        b1, b2, b3 = st.columns(3)
        new_morning = b1.number_input("Morning (L)", 0.0, 40.0, 6.0, 0.5, key="entry_morning")
        new_evening = b2.number_input("Evening (L)", 0.0, 40.0, 5.0, 0.5, key="entry_evening")
        new_fat = b3.number_input("Fat %", 0.0, 12.0, 6.5, 0.1, key="entry_fat")
        if st.button("Save today's record"):
            try:
                st.session_state.milk_df = add_entry(
                    df, new_animal, new_morning, new_evening, new_fat, new_temp
                )
                st.rerun()
            except ValueError as e:
                st.error(str(e))

    with st.expander("📋 All records"):
        show = df.sort_values(["date", "animal"], ascending=False).copy()
        show["date"] = show["date"].dt.strftime("%d %b")
        st.dataframe(show, hide_index=True)

# ---------------------------------------------------------------------
# TAB 2: Budget-friendly feed planner
# ---------------------------------------------------------------------
with tab2:
    st.subheader("Plan today's feed within your budget")

    animal = st.selectbox("Animal", sorted(df["animal"].unique()), key="feed_animal")
    g = df[df["animal"] == animal].sort_values("date")
    if "species" in g.columns and len(g):
        st.caption(f"{g['species'].iloc[-1]}")
    default_milk = float(g["litres"].iloc[-1]) if len(g) else 10.0
    milk_yield = st.number_input(
        "Milk per day (L)", 0.0, 40.0, default_milk, 0.5, key=f"feed_milk_{animal}"
    )
    budget = st.slider("Daily feed budget per animal (Rs.)", 300, 2500, 1000, 50)

    plan = calc_feed_plan(animal, milk_yield, budget)
    rows = [
        {
            "Feed": it["name_en"],
            "اردو": it["name_ur"],
            "Morning (kg)": it["morning_kg"],
            "Evening (kg)": it["evening_kg"],
            "Cost (Rs.)": it["cost_rs"],
        }
        for it in plan["items"].values()
    ]
    st.dataframe(pd.DataFrame(rows), hide_index=True)

    total = plan["total_cost_rs"]
    if plan["within_budget"]:
        st.success(f"✅ Plan costs **Rs. {total:,.0f}** per day. Within your Rs. {budget:,} budget.")
    else:
        st.warning(
            f"Budget is too low. The cheapest safe plan costs Rs. {total:,.0f} per day "
            f"(fodder and minerals are always kept)."
        )

    wanda = plan["items"].get("wanda", {}).get("total_kg", 0)
    khal = plan["items"].get("khal", {}).get("total_kg", 0)
    st.markdown(
        f"**English summary:** Feed {animal} ({milk_yield:g} L/day) the morning and evening "
        f"amounts above. Wanda + khal total {wanda + khal:.1f} kg/day."
    )

    if st.button("🤖 Get AI advice in Urdu"):
        with st.spinner("Preparing advice..."):
            text, used = call_ai(get_feed_advice, BACKUP_FEED_UR, animal, milk_yield, plan)
        urdu_box(text)
        backup_note(used)
        try:
            audio = None if used else text_to_speech(text)
        except Exception:
            audio = None
        if audio:
            st.audio(audio, format="audio/mp3")
    st.caption("General guidance only. Real needs depend on the animal.")

# ---------------------------------------------------------------------
# TAB 3: Fair milk rate & dodhi verifier
# ---------------------------------------------------------------------
with tab3:
    st.subheader("Is the dodhi paying you fairly?")

    c1, c2 = st.columns(2)
    litres = c1.number_input("Milk sold per day (L)", 0.0, 500.0, 35.0, 1.0)
    offer = c2.number_input("Dodhi's rate (Rs. per L)", 0.0, 500.0, float(DEFAULT_MIDDLEMAN_RATE), 5.0)
    c3, c4 = st.columns(2)
    fat = c3.number_input("Fat %", 0.0, 12.0, 6.5, 0.1, key="rate_fat")
    snf = c4.number_input("SNF %", 0.0, 15.0, float(DEFAULT_SNF), 0.1)

    if st.button("💰 Check my rate"):
        result = middleman_loss(litres, fat, offer, snf)
        result["total_fair"] = fair_total(litres, fat, snf)
        result["fat"] = fat
        st.session_state.fair_result = result

    r = st.session_state.fair_result
    if r:
        m1, m2 = st.columns(2)
        m1.metric("Fair rate", f"Rs. {r['fair_rate']:,.0f} /L")
        m2.metric("Dodhi's rate", f"Rs. {r['offered_rate']:,.0f} /L")
        if r["loss_per_day"] > 0:
            st.error(
                f"🚨 You lose **Rs. {r['loss_per_day']:,.0f} per day** "
                f"and about **Rs. {r['loss_per_month']:,.0f} per month**."
            )
            st.info(
                f"💬 Tell him: fat is {r['fat']}%, so the rate should be at least "
                f"Rs. {r['fair_rate']:,.0f} per litre."
            )
        else:
            st.success("✅ The dodhi's rate is fair.")
        st.bar_chart(
            pd.DataFrame(
                {"Rs. per litre": [r["offered_rate"], r["fair_rate"]]},
                index=["Dodhi pays", "Fair rate"],
            )
        )
        st.caption("Checked for the values you entered when you pressed the button.")

    with st.expander("See rate by fat %"):
        fats = [5.0, 5.5, 6.0, 6.5, 7.0, 7.5]
        st.dataframe(
            pd.DataFrame(
                {
                    "Fat %": fats,
                    "Fair rate (Rs./L)": [round(fair_total(1, f, snf)) for f in fats],
                }
            ),
            hide_index=True,
        )

# ---------------------------------------------------------------------
# TAB 4: Urdu voice assistant
# ---------------------------------------------------------------------
with tab4:
    st.subheader("Ask in your voice")
    st.caption("Speak in Urdu. The answer comes back in Urdu.")

    audio_in = st.audio_input("🎤 Tap to speak")
    typed = st.chat_input("Or type your question")

    st.caption("Quick questions")
    quick = [
        "آج دودھ کم کیوں ہے؟",
        "گرمی میں بھینس کی دیکھ بھال کیسے کریں؟",
        "دودھی کم ریٹ دے تو کیا کروں؟",
    ]
    for i, q in enumerate(quick):
        if st.button(q, key=f"quick_{i}"):
            st.session_state.pending_q = q

    question = None
    if st.session_state.pending_q:
        question, st.session_state.pending_q = st.session_state.pending_q, None
    if audio_in is not None:
        audio_id = (audio_in.name, audio_in.size)
        if audio_id != st.session_state.last_audio_id:
            st.session_state.last_audio_id = audio_id
            with st.spinner("Listening..."):
                heard, _ = call_ai(transcribe_audio, "", audio_in.getvalue())
            if heard.strip():
                question = heard
            else:
                st.warning("Could not understand the audio. Please try again or type your question.")
    if typed:
        question = typed

    if question:
        with st.spinner("Thinking..."):
            reply, used = call_ai(ask_assistant, BACKUP_ASSISTANT_UR, question)
        try:
            audio = None if used else text_to_speech(reply)
        except Exception:
            audio = None
        st.session_state.chat.append(
            {"q": question, "r": reply, "backup": used, "audio": audio}
        )

    if not st.session_state.chat:
        st.info("Tap the mic and speak, or pick a quick question.")

    for item in reversed(st.session_state.chat):
        urdu_box(item["q"], "q")
        urdu_box(item["r"])
        backup_note(item["backup"])
        if item["audio"]:
            st.audio(item["audio"], format="audio/mp3")
        st.divider()

# =====================================================================
# DEMO SETTINGS (delete this block before the final demo if you like)
# =====================================================================
with st.expander("⚙️ Demo settings"):
    st.checkbox(
        "Force backup mode (test what judges see if the internet fails)",
        key="force_backup",
    )
    if st.button("Reset data from data.csv"):
        st.session_state.milk_df = load_data()
        st.rerun()
    key_found = bool(os.environ.get("GROQ_API_KEY"))
    st.write("✅ AI key found" if key_found else "⚠️ GROQ_API_KEY not found. AI answers will use backups.")
