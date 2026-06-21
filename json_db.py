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

    # protocoale
    "espai": "spi",
    "s p i": "spi",
    "es pi ai": "spi",
    "es pe i": "spi",
    "es pi": "spi",
    "espy": "spi",
    "ex pi": "spi",
    "ex pe i": "spi",
    "spi protocol": "spi",
    "spdy": "spi",
    "es pi i": "spi",
    "spai": "spi",

    "u art": "uart",
    "iu art": "uart",
    "you art": "uart",
    "cuart": "uart",
    "quart": "uart",
    "iu a re te": "uart",
    "u a re te": "uart",

    "i doi c": "i2c",
    "ai tu si": "i2c",
    "ai doi si": "i2c",

    "ti si pi": "tcp",
    "iu di pi": "udp",
    "de en es": "dns",
    "ai pi": "ip",
    "ca a en": "can",
    "a de ce": "adc",
    "si pi iu": "cpu",
    "em si iu": "mcu",
    "ji pi i o": "gpio",
    "ge pe i o": "gpio",
    "ge pe ii o": "gpio",
    "ji pi ai o": "gpio",
    "gi pi ai o": "gpio",
    "ge pi i o": "gpio",
    "fii ai o": "gpio",
    "fi ai o": "gpio",
    "gi pi i o": "gpio",
    "ji pi ei o": "gpio",
    "pi dabluiu em": "pwm",
    "pi dabliu em": "pwm",
    "pi dablu em": "pwm",
    "pi vi em": "pwm",
    "pe ve me": "pwm",

    "es de a": "sda",
    "es di a": "sda",
    "sd a": "sda",
    "es si el": "scl",
    "es ce el": "scl",
    "e si el": "scl",

    "memoria kiss": "memoria cache",
    "memorie kiss": "memorie cache",
    "memoria cash": "memoria cache",
    "memorie cash": "memorie cache",
    "memoria ches": "memoria cache",
    "memorie ches": "memorie cache",
    "memoriei cash": "memoriei cache",
    "memoriei ches": "memoriei cache",
    "memoriei kiss": "memoriei cache",
    "memorii cash": "memorii cache",
    "de cash": "de cache",
    "cash ul": "cache ul",
    "cash-ul": "cache-ul",

    "rauter": "router",
    "rauterul": "routerul",
    "ruter": "router",
    "ruterul": "routerul",
    "rooter": "router",

    "ef pe ge a": "fpga",
    "ef pe je a": "fpga",
    "ef pi gi ei": "fpga",
    "ef pi ge a": "fpga",
    "fe pe ge a": "fpga",

    "mod bus": "modbus",
    "mod bas": "modbus",
    "modbas": "modbus",
    "mode bus": "modbus",

    "de de er": "ddr",
    "de de re": "ddr",
    "di di ar": "ddr",
    "di di er": "ddr",

    "boot loader": "bootloader",
    "but loader": "bootloader",
    "butloudăr": "bootloader",
    "but louder": "bootloader",

    "em chiu ti ti": "mqtt",
    "em chiu te te": "mqtt",
    "em cu ti ti": "mqtt",
    "em chiu ti te": "mqtt",
    "em qu ti ti": "mqtt",

    "ax te te pe": "http",
    "haș te te pe": "http",
    "hac te te pe": "http",
    "ha te te pe": "http",
    "aci te te pe": "http",
    "hatch te te pe": "http",

    "de haș te 22": "dht22",
    "de haș te douăzeci și doi": "dht22",
    "dht 22": "dht22",
    "de hac te 22": "dht22",
    "d h t 22": "dht22",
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


# Cuvinte prea generice pentru a identifica subiectul unei întrebări. Sunt
# excluse din termenii distinctivi, ca să nu slăbească garda anti-confuzie.
GENERIC_TOKENS = {
    "de", "un", "o", "si", "la", "ce", "este", "in", "din", "intr", "pe",
    "cu", "se", "al", "ale", "ul", "ului", "protocol", "sistem", "memorie",
    "dispozitiv", "retea", "tip", "fel",
}


def _keyword_tokens(item: dict) -> set:
    """Tokenii din keyword-urile unei intrări, exceptând cuvintele generice."""

    tokens = set()
    for keyword in item["keywords"]:
        for tok in normalize_text(keyword).split():
            if len(tok) >= 2 and tok not in GENERIC_TOKENS:
                tokens.add(tok)
    return tokens


def _discriminative_terms(data: Database) -> List[set]:
    """Termenii care identifică *unic* subiectul fiecărei intrări.

    Pentru fiecare intrare, păstrează doar tokenii din keywords care apar într-o
    singură intrare din bază (frecvență de document = 1). Astfel, cuvinte-atribut
    împărtășite de mai multe subiecte (ex. „analogic", prezent atât la senzori
    cât și la ADC) sunt excluse, rămânând doar identificatorii reali de subiect
    (acronime, denumiri proprii). Sunt baza gărzii anti-confuzie și se derivă
    automat, fără liste întreținute manual.
    """

    per_item = [_keyword_tokens(item) for item in data]

    document_frequency: Dict[str, int] = {}
    for tokens in per_item:
        for tok in tokens:
            document_frequency[tok] = document_frequency.get(tok, 0) + 1

    return [
        {tok for tok in tokens if document_frequency[tok] == 1}
        for tokens in per_item
    ]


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
    disc_terms = _discriminative_terms(data)
    scores: List[Tuple[float, str, frozenset, str]] = []

    for item, terms in zip(data, disc_terms):
        for q in item["questions"]:
            q_norm = normalize_text(q)

            if q_norm == user_norm:
                return item["answer"], "database"

            score = similarity(user_norm, q_norm)
            scores.append((score, item["answer"], frozenset(terms), q_norm))

        for keyword in item["keywords"]:
            kw_norm = normalize_text(keyword)
            if kw_norm and re.search(rf"\b{re.escape(kw_norm)}\b", user_norm):
                return item["answer"], "database"

    # Selectează top-k cele mai bune scoruri
    top_k_scores = sorted(scores, key=lambda s: s[0], reverse=True)[:k]

    if top_k_scores:
        best_score, best_answer, best_terms, best_q_norm = top_k_scores[0]
        if best_score >= threshold:
            # Gardă anti-confuzie, derivată automat din baza de cunoștințe:
            # dacă întrebarea potrivită conține un identificator de subiect
            # (termen discriminativ) pe care întrebarea utilizatorului nu îl are
            # (nici ca sinonim din aceeași intrare), atunci subiectul diferă și
            # potrivirea fuzzy e înșelătoare (ex. „http" potrivit cu „spi",
            # „comparator" cu „senzor"). Substring-ul tolerează flexiunea.
            subject_in_match = any(t in best_q_norm for t in best_terms)
            subject_in_user = any(t in user_norm for t in best_terms)
            if subject_in_match and not subject_in_user:
                return None, None
            return best_answer, "database"

    return None, None