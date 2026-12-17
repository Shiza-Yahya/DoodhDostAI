"""PART 1 — AI & Backend  (owner: Member 1)
CONTRACT (names/args/returns are frozen):
  ask_assistant(question: str) -> str            simple URDU SCRIPT answer, always
  get_feed_advice(animal: str, milk_yield: float, feeds: dict) -> str   URDU SCRIPT; `feeds` = logic.calc_feed_plan(...)
  transcribe_audio(audio_bytes: bytes) -> str    Urdu text of the farmer's voice
  text_to_speech(text: str) -> bytes             MP3 bytes of Urdu speech (b"" if unavailable)
RULES: (1) NEVER raise — on any error/timeout return the built-in backup answer (PRD: demo must not crash).
       (2) Answer in simple Urdu script even if the question is Roman Urdu/English.
       (3) Do the maths in logic.py, not here — the AI only EXPLAINS numbers it is given.
       (4) Keys come from environment variables (see .env.example). Never commit keys.
Implementations below are a first untested draft (no network in the skeleton build) — verify & improve."""
import io, os
try:
    from dotenv import load_dotenv; load_dotenv()
except Exception:
    pass

LLM_MODEL = "llama-3.3-70b-versatile"   # check Groq's current model list
STT_MODEL = "whisper-large-v3"

SYSTEM_PROMPT_UR = ("آپ 'دودھ دوست' ہیں، پاکستانی چھوٹے ڈیری فارمرز کے مددگار۔ ہمیشہ آسان اردو رسم الخط میں "
                    "جواب دیں، چاہے سوال رومن اردو یا انگریزی میں ہو۔ جواب مختصر رکھیں اور 3 آسان اقدامات دیں۔ "
                    "بیماری کی صورت میں ڈاکٹر سے رجوع کرنے کا مشورہ لازمی دیں۔ دی گئی تعداد اور اعداد خود نہ بدلیں۔")

BACKUP_ANSWER_UR = ("1) جانور کو ٹھنڈا اور صاف پانی دیں اور سایہ فراہم کریں۔\n"
                    "2) تھن اور دودھ کا معائنہ کریں، سوجن یا گانٹھ ہو تو دھیان دیں۔\n"
                    "3) بخار یا مسئلہ جاری رہے تو فوراً ویٹرنری ڈاکٹر کو دکھائیں۔")


def _client():
    from groq import Groq
    return Groq(api_key=os.environ["GROQ_API_KEY"])


def _chat(user_prompt: str) -> str:
    r = _client().chat.completions.create(
        model=LLM_MODEL, timeout=10,
        messages=[{"role": "system", "content": SYSTEM_PROMPT_UR},
                  {"role": "user", "content": user_prompt}])
    return r.choices[0].message.content.strip()


def ask_assistant(question: str) -> str:
    try:
        return _chat(question)
    except Exception:
        return BACKUP_ANSWER_UR


def get_feed_advice(animal: str, milk_yield: float, feeds: dict) -> str:
    try:
        lines = [f"{v['name_ur']}: صبح {v['morning_kg']} کلو، شام {v['evening_kg']} کلو" for v in feeds["items"].values()]
        prompt = (f"جانور: {animal}، روزانہ دودھ: {milk_yield} لیٹر، کل خرچ: {feeds['total_cost_rs']} روپے۔\n"
                  "خوراک کا منصوبہ:\n" + "\n".join(lines) + "\nاس منصوبے کی آسان اردو میں وضاحت کریں۔")
        return _chat(prompt)
    except Exception:
        return "خوراک کا منصوبہ اوپر دیے گئے وزن کے مطابق صبح اور شام آدھا آدھا دیں۔ ہر وقت صاف پانی مہیا رکھیں۔"


def transcribe_audio(audio_bytes: bytes) -> str:
    try:
        r = _client().audio.transcriptions.create(file=("voice.wav", audio_bytes), model=STT_MODEL, language="ur")
        return r.text.strip()
    except Exception:
        return ""


def text_to_speech(text: str) -> bytes:
    try:
        from gtts import gTTS
        buf = io.BytesIO(); gTTS(text, lang="ur").write_to_fp(buf)
        return buf.getvalue()
    except Exception:
        return b""
