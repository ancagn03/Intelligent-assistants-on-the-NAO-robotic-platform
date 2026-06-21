from __future__ import annotations

from openai import OpenAI
import re

from config import (
    AZURE_OPENAI_API_KEY,
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_MODEL,
)


SYSTEM_PROMPT = (
    "Ești un asistent educațional universitar. "
    "Răspunde scurt și la obiect, în cel mult 2-3 propoziții. "
    "Mergi direct la esența răspunsului, fără introduceri și fără detalii suplimentare. "
    "Dacă întrebarea este tehnică, explică pe înțelesul unui student, dar concis. "
    "Nu folosi emoji, emoticoane sau simboluri decorative."
    "Nu inventa informații și nu oferi răspunsuri dacă nu ești sigur."
)

EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FA6F"
    "\U0001FA70-\U0001FAFF"
    "\U00002700-\U000027BF"
    "\U00002600-\U000026FF"
    "]+",
    flags=re.UNICODE,
)


client = OpenAI(
    api_key=AZURE_OPENAI_API_KEY,
    base_url=f"{AZURE_OPENAI_ENDPOINT.rstrip('/')}/openai/v1/",
)


def _build_messages(user_question: str) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": user_question,
        },
    ]


def _remove_emoji(text: str) -> str:
    cleaned_text = EMOJI_PATTERN.sub("", text)
    return re.sub(r"\s+", " ", cleaned_text).strip()


def generate_response(user_question: str) -> str:
    normalized_question = user_question.strip()
    if not normalized_question:
        return "Îmi pare rău, nu am primit o întrebare validă."

    try:
        response = client.chat.completions.create(
            model=AZURE_OPENAI_MODEL,
            messages=_build_messages(normalized_question),
            temperature=0.3,
            max_tokens=150,
        )
    except Exception as exc:
        print(f"[ERROR] OpenAI request failed: {exc}")
        return "Îmi pare rău, serviciul generativ nu este disponibil momentan."

    output_text = _remove_emoji((response.choices[0].message.content or "").strip())
    if output_text:
        return output_text

    return "Îmi pare rău, nu am putut genera un răspuns momentan."