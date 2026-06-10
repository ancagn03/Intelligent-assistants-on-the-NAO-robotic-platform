"""Mini-bibliotecă pentru accesul la baza de răspunsuri.

Baza de date este un fișier JSON cu o listă de elemente. Fiecare element are:
  - id
  - subject
  - difficulty
  - keywords: listă de cuvinte cheie
  - questions: listă de întrebări
  - answer: textul de răspuns

Funcțiile de aici normalizează întrebarea utilizatorului (elimină diacritice,
punctuație etc.) și caută o potrivire suficient de bună.
"""

from __future__ import annotations

import json
import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple


DatabaseEntry = Dict[str, Any]
Database = List[DatabaseEntry]
AnswerResult = Tuple[Optional[str], Optional[str]]


REPLACEMENTS: Dict[str, str] = {
    "micro controller": "microcontroler",
    "micro-controller": "microcontroler",
    "micro procesor": "microprocesor",

    # protocoale — ordinea contează: mai specific înaintea celui mai general
    "espai": "spi",
    "s p i": "spi",
    "es pe i": "spi",
    "spi protocol": "spi",

    "you art": "uart",
    "iu art": "uart",
    "u art": "uart",

    "ai doi si": "i2c",
    "ai tu si": "i2c",
    "i doi c": "i2c",

    "ti si pi": "tcp",
    "iu di pi": "udp",
    "de en es": "dns",
    "ai pi": "ip",
    "ca a en": "can",
    "a de ce": "adc",
    "si pi iu": "cpu",
    "em si iu": "mcu",
    "ji pi i o": "gpio",
    "pi dabluiu em": "pwm",
}

PUNCTUATION_PATTERN = re.compile(r"[^\w\s]")
WHITESPACE_PATTERN = re.compile(r"\s+")


def load_database(path: str = "database.json") -> Database:
    """Încarcă baza de date de întrebări/ răspunsuri dintr-un fișier JSON."""

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_text(text: str) -> str:
    """Normalizează un text pentru comparare.

    - trece la litere mici
    - elimină diacriticele
    - înlocuiește expresii frecvent transcrise greșit
    - elimină semne de punctuație
    - compactă spațiile
    """

    text = text.lower().strip()

    # elimină diacritice
    text = "".join(
        c for c in unicodedata.normalize("NFD", text)
        if unicodedata.category(c) != "Mn"
    )

    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)

    text = PUNCTUATION_PATTERN.sub("", text)
    text = WHITESPACE_PATTERN.sub(" ", text).strip()
    return text


def similarity(a: str, b: str) -> float:
    """Returnează scorul de similitudine între două șiruri."""

    return SequenceMatcher(None, a, b).ratio()


def find_answer(
    user_question: str,
    data: Database,
    threshold: float = 0.78,
    k: int = 5,
) -> AnswerResult:
    """Caută un răspuns în baza de date cu selecție top-k.

    Întâi încearcă o potrivire exactă (după normalizare). Dacă nu există, caută
    cele mai bune k întrebări după scor de similitudine. Dacă cel mai bun scor
    din top-k trece pragul, se returnează răspunsul. Dacă nu, se returnează
    (None, None) pentru a indica că trebuie folosit un serviciu extern.
    """

    user_norm = normalize_text(user_question)
    scores: List[Tuple[float, str]] = []

    for item in data:
        for q in item["questions"]:
            q_norm = normalize_text(q)

            if q_norm == user_norm:
                return item["answer"], "database"

            score = similarity(user_norm, q_norm)
            scores.append((score, item["answer"]))

        for keyword in item["keywords"]:
            kw_norm = normalize_text(keyword)
            if kw_norm and re.search(rf"\b{re.escape(kw_norm)}\b", user_norm):
                return item["answer"], "database"

    # Selectează top-k cel mai buni scoruri
    top_k_scores = sorted(scores, reverse=True)[:k]

    if top_k_scores:
        best_score, best_answer = top_k_scores[0]
        if best_score >= threshold:
            return best_answer, "database"

    return None, None