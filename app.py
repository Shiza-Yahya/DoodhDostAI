"""PART 3 — Streamlit UI  (owner: Member 3).  Run:  streamlit run app.py
The UI only CALLS functions from logic.py and ai.py (contract in README). No maths or prompts here.
4 tabs: Dashboard | Feed Planner | Fair Rate | AI Assistant (voice-first)."""
import streamlit as st
import ai, logic
from constants import ANIMALS, VET_DISCLAIMER_UR, VET_DISCLAIMER_EN, DEFAULT_MIDDLEMAN_RATE

st.set_page_config(page_title="DoodhDost AI", page_icon="🐃", layout="centered")


def urdu(text):
    """Show Urdu right-to-left with a readable size."""
    st.markdown(f"<div dir='rtl' style='font-size:1.15rem;line-height:2'>{text}</div>".replace("\n", "<br>"),
                unsafe_allow_html=True)


if "df" not in st.session_state:
    st.session_state.df = logic.load_data()
df = st.session_state.df

st.title("🐃 DoodhDost AI | دودھ دوست")
tab_dash, tab_feed, tab_rate, tab_ai = st.tabs(["📊 Dashboard", "🌾 Feed Planner", "💰 Fair Rate", "🎙️ AI Assistant"])

# ---------------- Tab 1: Dashboard ----------------
with tab_dash:
    today = df[df["date"] == df["date"].max()]
    alerts = logic.check_yield_drop(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Milk today (L)", round(today["litres"].sum(), 1))
    c2.metric("Avg fat %", round(today["fat_percent"].mean(), 1))
    c3.metric("Active alerts", len(alerts))
    c4.metric("Fair-rate gain/month (Rs)", f"{logic.estimate_monthly_gain(df):,.0f}")
    st.line_chart(df.pivot(index="date", columns="animal", values="litres"))

    for a in alerts:
        st.error(f"🔴 {a['animal']}: {a['today_litres']} L today vs {a['avg_litres']} L average "
                 f"(-{a['drop_pct']}%) at {a['temp_c']:.0f}°C")
        if st.button(f"Care steps for {a['animal']} / دیکھ بھال", key=f"care_{a['animal']}"):
            urdu(ai.ask_assistant(f"{a['animal']} کا دودھ {a['drop_pct']} فیصد کم ہوا ہے، درجہ حرارت {a['temp_c']:.0f} ہے۔ کیا کریں؟"))
        urdu(VET_DISCLAIMER_UR); st.caption(VET_DISCLAIMER_EN)

    with st.expander("➕ Add today's milk / آج کا دودھ درج کریں"):
        with st.form("entry"):
            animal = st.selectbox("Animal", ANIMALS)
            m = st.number_input("Morning litres", 0.0, 50.0, 4.0)
            e = st.number_input("Evening litres", 0.0, 50.0, 4.0)
            fat = st.number_input("Fat %", 0.0, 12.0, 6.0)
            temp = st.number_input("Temperature °C", 0.0, 55.0, 35.0)
            if st.form_submit_button("Save"):
                st.session_state.df = logic.add_entry(df, animal, m, e, fat, temp)
                st.rerun()

# ---------------- Tab 2: Feed Planner ----------------
with tab_feed:
    animal = st.selectbox("Animal", ANIMALS, key="feed_animal")
    last = float(df[df["animal"] == animal]["litres"].iloc[-1])
    yield_l = st.number_input("Milk per day (L)", 0.0, 40.0, round(last, 1))
    budget = st.number_input("Daily feed budget (Rs, 0 = no limit)", 0, 5000, 0)
    if st.button("Make plan / منصوبہ بنائیں"):
        plan = logic.calc_feed_plan(animal, yield_l, budget or None)
        st.table([{"Item": v["name_en"], "اردو": v["name_ur"], "Morning kg": v["morning_kg"],
                   "Evening kg": v["evening_kg"], "Cost Rs": v["cost_rs"]} for v in plan["items"].values()])
        st.write(f"**Total: Rs {plan['total_cost_rs']}/day**" + ("" if plan["within_budget"] else " — above budget"))
        urdu(ai.get_feed_advice(animal, yield_l, plan))

# ---------------- Tab 3: Fair Rate ----------------
with tab_rate:
    litres = st.number_input("Litres sold per day", 0.0, 500.0, 35.0)
    fat = st.number_input("Fat %", 0.0, 12.0, 6.4, key="rate_fat")
    offer = st.number_input("Dodhi's offer (Rs/L)", 0.0, 500.0, DEFAULT_MIDDLEMAN_RATE)
    r = logic.calc_middleman_loss(litres, fat, offer)
    st.metric("Fair rate (Rs/L)", r["fair_rate"])
    st.metric("Total fair value today (Rs)", f"{logic.calc_fair_rate(litres, fat):,.0f}")
    if r["loss_per_litre"] > 0:
        st.warning(f"You lose Rs {r['loss_per_day']:,.0f}/day  (Rs {r['loss_per_month']:,.0f}/month)")
    else:
        st.success("Offer is fair ✅")

# ---------------- Tab 4: AI Assistant (voice-first) ----------------
with tab_ai:
    st.write("🎙️ Record your question in Urdu / اردو میں سوال بولیں")
    audio = st.audio_input("Record")
    typed = st.text_input("…or type / یا لکھیں")
    question = typed
    if audio is not None:
        question = ai.transcribe_audio(audio.getvalue())
        urdu(f"آپ نے کہا: {question}")
    if question and st.button("Ask / پوچھیں"):
        answer = ai.ask_assistant(question)
        urdu(answer)
        speech = ai.text_to_speech(answer)
        if speech:
            st.audio(speech, format="audio/mp3")
        urdu(VET_DISCLAIMER_UR)
