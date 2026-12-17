# DoodhDost AI — Local Dairy Farm Assistant
Pak Angels 48-Hour AI Innovation Challenge · Streamlit + Groq/Gemini · Urdu (script + voice) & English

## Who owns what (edit ONLY your own files)
| Member | Role | Files |
|---|---|---|
| 1 | AI & Backend | `ai.py` |
| 2 | Data & Logic | `logic.py`, `data.csv` |
| 3 | Streamlit UI + integration | `app.py` |
| 4 | Research, testing, pitch | `constants.py` (real prices/rates), `tests/`, slides, demo video |
`constants.py` is shared: change only by small PR + tell the group.

## Frozen contract (names, arguments, return types)
| Function | File | Returns |
|---|---|---|
| `ask_assistant(question)` | ai.py | `str` — simple Urdu script |
| `get_feed_advice(animal, milk_yield, feeds)` | ai.py | `str` — Urdu script; `feeds` = dict from `calc_feed_plan` |
| `transcribe_audio(audio_bytes)` | ai.py | `str` — Urdu text (`""` on failure) |
| `text_to_speech(text)` | ai.py | `bytes` — MP3 (`b""` on failure) |
| `check_yield_drop(df)` | logic.py | `list[dict]` — `animal, today_litres, avg_litres, drop_pct, temp_c`; `[]` if none |
| `calc_fair_rate(litres, fat_percent)` | logic.py | `float` — total Rs |
| `calc_feed_plan(animal, milk_yield, daily_budget=None)` | logic.py | `dict` — items with morning/evening kg + cost |
| `calc_middleman_loss(litres, fat_percent, offered_rate)` | logic.py | `dict` — fair rate, loss per litre/day/month |
| `load_data()`, `add_entry(...)`, `estimate_monthly_gain(df)` | logic.py | DataFrame / DataFrame / float |

`data.csv` columns: `date, animal, species, morning_litres, evening_litres, litres, fat_percent, temp_c`.
Definitions: drop alert = latest day is ≥12% below the animal's own average of the previous (up to 7) days.
Fair rate = fat% × Rs 35 (+ SNF adjustment); 6.0% fat → Rs 210/L.

## Rules that prevent integration problems
1. Skeleton already runs end to end with working stubs — replace internals, never signatures.
2. Need a different signature/field? Tell the group first, then update README + `tests/test_contract.py` in the same PR.
3. AI functions must never raise (backup Urdu answer on error). Maths lives in `logic.py`, not in prompts.
4. Run `pytest` before every push. Branch per member (`m1-ai`, `m2-logic`, `m3-ui`), merge via PR into `main`.
5. Keys in `.env` locally / Streamlit Cloud Secrets. Never commit them.

## Run
```
pip install -r requirements.txt
cp .env.example .env   # add GROQ_API_KEY
pytest
streamlit run app.py
```
Deploy: Streamlit Community Cloud → add `GROQ_API_KEY` in Secrets.
