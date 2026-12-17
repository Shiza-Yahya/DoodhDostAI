"""Contract tests. Everyone runs `pytest` before every push. If this is red, you broke someone else's work."""
import inspect, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import ai, logic

def params(fn): return list(inspect.signature(fn).parameters)

def test_ai_signatures():
    assert params(ai.ask_assistant)[:1] == ["question"]
    assert params(ai.get_feed_advice)[:3] == ["animal", "milk_yield", "feeds"]
    assert params(ai.transcribe_audio)[:1] == ["audio_bytes"]
    assert params(ai.text_to_speech)[:1] == ["text"]

def test_logic_signatures():
    assert params(logic.check_yield_drop) == ["df"]
    assert params(logic.calc_fair_rate)[:2] == ["litres", "fat_percent"]

def test_ai_never_raises_and_returns_right_types(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    plan = logic.calc_feed_plan("Rani", 9)
    assert isinstance(ai.ask_assistant("test"), str) and ai.ask_assistant("test")
    assert isinstance(ai.get_feed_advice("Rani", 9, plan), str)
    assert isinstance(ai.transcribe_audio(b"x"), str)
    assert isinstance(ai.text_to_speech("x"), bytes)

def test_data_columns_and_alert():
    df = logic.load_data()
    assert {"date", "animal", "litres", "fat_percent", "temp_c"} <= set(df.columns)
    alerts = logic.check_yield_drop(df)
    assert isinstance(alerts, list) and alerts[0]["animal"] == "Gori"
    assert {"animal", "today_litres", "avg_litres", "drop_pct"} <= set(alerts[0])

def test_fair_rate():
    assert logic.calc_fair_rate(1, 6.0) == 210
    assert logic.calc_fair_rate(10, 7.0) > logic.calc_fair_rate(10, 6.0)

def test_feed_plan_split_and_budget():
    p = logic.calc_feed_plan("Rani", 9)
    for v in p["items"].values():
        assert abs(v["morning_kg"] + v["evening_kg"] - v["total_kg"]) < 0.02
    assert logic.calc_feed_plan("Rani", 9, 400)["total_cost_rs"] < p["total_cost_rs"]
