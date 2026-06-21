"""Script de evaluare a mecanismului de regăsire lexicală.

Acest script reproduce logica de potrivire din ``json_db.py`` și o aplică pe un
set de test definit mai jos, calculând:

  * comportamentul mecanismului de regăsire (potriviri corecte, fallback);
  * distribuția surselor de răspuns;
  * distribuția scorurilor de similaritate (+ histogramă);
  * analiza pragului de relevanță (sweep pe mai multe valori);
  * efectul stratului de normalizare asupra acronimelor tehnice;
  * câteva cazuri reprezentative.

Rulare:
    python eval_retrieval.py

Rezultatele numerice se afișează la consolă, iar histograma este salvată în
``figuri/eval_distributie_scoruri.png``.
"""

from __future__ import annotations

import os
import re
import unicodedata
from difflib import SequenceMatcher
from typing import Dict, List, Optional, Tuple

from json_db import REPLACEMENTS, load_database

DATABASE_PATH = "database.json"
THRESHOLD = 0.78

PUNCTUATION_PATTERN = re.compile(r"[^\w\s]")
WHITESPACE_PATTERN = re.compile(r"\s+")


def normalize_text(text: str, use_replacements: bool = True) -> str:
    """Normalizare identică cu cea din json_db, cu opțiune de dezactivare a
    stratului de înlocuiri (folosit la testul de normalizare)."""

    text = text.lower().strip()
    text = "".join(
        c for c in unicodedata.normalize("NFD", text)
        if unicodedata.category(c) != "Mn"
    )

    if use_replacements:
        for old, new in REPLACEMENTS.items():
            text = text.replace(old, new)

    text = PUNCTUATION_PATTERN.sub("", text)
    text = WHITESPACE_PATTERN.sub(" ", text).strip()
    return text


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def retrieve(
    user_question: str,
    data,
    threshold: float = THRESHOLD,
    use_replacements: bool = True,
    use_keyword: bool = True,
    use_similarity: bool = True,
) -> Tuple[Optional[int], float, str]:
    """Reproduce find_answer, dar întoarce id-ul intrării potrivite, cel mai bun
    scor și sursa ("database" / "fallback").

    Flag-urile ``use_keyword`` și ``use_similarity`` permit dezactivarea
    nivelurilor de potrivire pentru analiza de ablație. Potrivirea exactă este
    întotdeauna activă."""

    user_norm = normalize_text(user_question, use_replacements)
    best_score = 0.0
    scored: List[Tuple[float, int]] = []

    for item in data:
        for q in item["questions"]:
            q_norm = normalize_text(q, use_replacements)
            if q_norm == user_norm:
                return item["id"], 1.0, "database"
            score = similarity(user_norm, q_norm)
            scored.append((score, item["id"]))

        if use_keyword:
            for keyword in item["keywords"]:
                kw_norm = normalize_text(keyword, use_replacements)
                if kw_norm and re.search(rf"\b{re.escape(kw_norm)}\b", user_norm):
                    return item["id"], 1.0, "database"

    if use_similarity and scored:
        best_score, best_id = max(scored, key=lambda t: t[0])
        if best_score >= threshold:
            return best_id, best_score, "database"
        return None, best_score, "fallback"

    return None, best_score, "fallback"


# ---------------------------------------------------------------------------
# Setul de test
# ---------------------------------------------------------------------------
# Fiecare element: (întrebare, id_corect sau None pentru întrebări din afara
# bazei). Întrebările din bază sunt reformulări diferite de variantele indexate.

IN_BASE: List[Tuple[str, int]] = [
    ("Ce reprezintă un microcontroler?", 1),
    ("Îmi poți explica ce e un microcontroler?", 1),
    ("Care e deosebirea dintre un microprocesor și un microcontroler?", 2),
    ("Ce fel de memorie se găsește într-un microcontroler?", 3),
    ("La ce sunt buni pinii GPIO?", 4),
    ("Cum transformă microcontrolerul un semnal analogic într-un număr?", 5),
    ("Care este rolul unui temporizator?", 6),
    ("Cum controlez viteza unui motor folosind PWM?", 7),
    ("Cum funcționează protocolul I2C?", 8),
    ("Ce reprezintă liniile SDA și SCL?", 8),
    ("La ce folosește protocolul SPI?", 9),
    ("Care sunt liniile folosite de SPI?", 9),
    ("Cum funcționează comunicația UART?", 10),
    ("Ce reprezintă o întrerupere?", 11),
    ("Prin ce diferă polling-ul de o întrerupere?", 12),
    ("Cum am putea defini un sistem embedded?", 13),
    ("Prin ce se deosebește un senzor de un actuator?", 14),
    ("Care e diferența dintre arhitectura Harvard și Von Neumann?", 15),
    ("Când folosim TCP și când UDP?", 16),
    ("La ce este utilă o adresă IP?", 17),
    ("Cum află calculatorul adresa unui site web?", 18),
    ("Unde se folosește magistrala CAN?", 19),
    ("Care este rolul procesorului?", 20),
    ("De ce este importantă memoria cache?", 21),
    ("Prin ce diferă memoria RAM de ROM?", 22),
    ("Ce rol are un router într-o rețea?", 23),
    ("Ce face un switch într-o rețea locală?", 24),
    ("La ce folosește masca de rețea?", 25),
    ("Cum funcționează modelul client server?", 26),
    ("Cum alegem baud rate-ul la UART?", 27),
    ("De ce este folosită des comunicația serială?", 28),
    ("Prin ce diferă un senzor analogic de unul digital?", 29),
    ("De ce un LED are nevoie de rezistor?", 30),
]

# Negative "ușoare": întrebări din domenii complet diferite de baza de
# cunoștințe. Verifică respingerea evidentă.
OUT_EASY: List[Tuple[str, Optional[int]]] = [
    ("Care este capitala Franței?", None),
    ("Ce este învățarea automată?", None),
    ("Cum funcționează un motor cu ardere internă?", None),
    ("Ce limbaj de programare îmi recomanzi pentru web?", None),
    ("Cum gătesc o pizza acasă?", None),
    ("Ce este o bază de date relațională?", None),
    ("Cum instalez un sistem de operare Linux?", None),
    ("Cum funcționează un panou solar?", None),
]

# Negative "grele": întrebări DIN ACELAȘI DOMENIU (electronică, microcontrolere,
# rețele, protocoale) care însă NU au răspuns în baza de cunoștințe. Acestea
# testează corect capacitatea de respingere, fiindcă partajează vocabular tehnic
# cu intrările indexate.
OUT_HARD: List[Tuple[str, Optional[int]]] = [
    ("Ce este un FPGA?", None),
    ("Cum funcționează protocolul Modbus?", None),
    ("Ce este un watchdog timer?", None),
    ("Cum funcționează memoria DDR?", None),
    ("Ce este un bootloader?", None),
    ("Cum funcționează protocolul MQTT?", None),
    ("Ce este un registru de deplasare?", None),
    ("Cum funcționează un releu electromecanic?", None),
    ("Ce este protocolul HTTP?", None),
    ("Cum funcționează o memorie SD card?", None),
    ("Ce este un cristal de cuarț într-un microcontroler?", None),
    ("Cum funcționează un senzor de temperatură DHT22?", None),
    ("Ce este DMA într-un microcontroler?", None),
    ("Cum funcționează protocolul OneWire?", None),
    ("Ce este un comparator analogic?", None),
]

OUT_OF_BASE: List[Tuple[str, Optional[int]]] = OUT_EASY + OUT_HARD

# Test de normalizare: pentru fiecare acronim, o întrebare în care acronimul a
# fost transcris fonetic (așa cum tinde să producă motorul STT). Forma fonetică
# provine din cheile dicționarului REPLACEMENTS din json_db.
NORMALIZATION_CASES: List[Tuple[str, str, int]] = [
    ("SPI", "Ce este es pe i?", 9),
    ("I2C", "Ce este ai doi si?", 8),
    ("UART", "Ce este iu art?", 10),
    ("MCU", "Ce înseamnă em si iu?", 1),
    ("PWM", "Ce este pi dabluiu em?", 7),
]


def fmt_pct(num: int, den: int) -> str:
    return f"{(100.0 * num / den):.0f}" if den else "0"


def characterize(data) -> None:
    import collections

    n_entries = len(data)
    n_questions = sum(len(item["questions"]) for item in data)
    n_keywords = sum(len(item["keywords"]) for item in data)
    subjects = collections.Counter(item["subject"] for item in data)

    print("\n[caracterizare] Baza de cunoștințe")
    print(f"  Intrări: {n_entries}")
    print(f"  Întrebări indexate: {n_questions} (medie {n_questions/n_entries:.1f}/intrare)")
    print(f"  Cuvinte-cheie: {n_keywords} (medie {n_keywords/n_entries:.1f}/intrare)")
    for s, c in subjects.most_common():
        print(f"    {s}: {c}")


def main() -> None:
    data = load_database(DATABASE_PATH)
    id2subj = {item["id"]: item["subject"] for item in data}
    n_in = len(IN_BASE)
    n_easy = len(OUT_EASY)
    n_hard = len(OUT_HARD)
    n_out = len(OUT_OF_BASE)
    total = n_in + n_out

    characterize(data)

    # --- Comportamentul mecanismului de regăsire -------------------------
    correct_in = 0          # întrebări din bază potrivite cu intrarea corectă
    wrong_in = 0            # întrebări din bază potrivite cu altă intrare
    fallback_unnecessary = 0  # întrebări din bază trimise greșit la fallback
    final_correct = 0         # răspuns final corect (global)

    in_scores: List[float] = []
    easy_scores: List[float] = []
    hard_scores: List[float] = []
    confusions: List[Tuple[str, int, int]] = []

    for q, gold in IN_BASE:
        matched_id, score, source = retrieve(q, data)
        in_scores.append(score)
        if source == "database":
            if matched_id == gold:
                correct_in += 1
                final_correct += 1
            else:
                wrong_in += 1
                confusions.append((q, gold, matched_id))
        else:
            fallback_unnecessary += 1

    fb_easy_correct = 0
    for q, _ in OUT_EASY:
        _, score, source = retrieve(q, data)
        easy_scores.append(score)
        if source == "fallback":
            fb_easy_correct += 1
            final_correct += 1

    fb_hard_correct = 0
    for q, _ in OUT_HARD:
        _, score, source = retrieve(q, data)
        hard_scores.append(score)
        if source == "fallback":
            fb_hard_correct += 1
            final_correct += 1

    fallback_correct = fb_easy_correct + fb_hard_correct
    out_scores = easy_scores + hard_scores

    db_answers = sum(1 for q, _ in IN_BASE if retrieve(q, data)[2] == "database")
    fb_answers = total - db_answers

    print("\n" + "=" * 70)
    print(f"Set de test: N = {total} ({n_in} din bază, {n_easy} negative ușoare, {n_hard} negative grele)")
    print("=" * 70)

    print("\n[tab:regasire] Comportamentul mecanismului de regăsire")
    print(f"  Potriviri corecte (întrebări din bază):             {correct_in}/{n_in}")
    print(f"  Potriviri greșite (altă intrare din bază):          {wrong_in}/{n_in}")
    print(f"  Fallback activat corect (în afara bazei):           {fallback_correct}/{n_out}")
    print(f"    - din care pe negative ușoare:                    {fb_easy_correct}/{n_easy}")
    print(f"    - din care pe negative grele:                     {fb_hard_correct}/{n_hard}")
    print(f"  Fallback activat inutil (întrebări din bază):        {fallback_unnecessary}/{n_in}")
    print(f"  Răspunsuri finale corecte (global):                 {final_correct}/{total}")

    # --- Tabel confuzii --------------------------------------------------
    print("\n[tab:confuzii] Potriviri greșite (confuzii interne)")
    same_subject = 0
    for q, gold, got in confusions:
        same = id2subj[gold] == id2subj[got]
        same_subject += same
        marca = "același subiect" if same else "subiect diferit"
        print(f"  id{gold}({id2subj[gold]}) -> id{got}({id2subj[got]}) [{marca}] | {q}")
    print(f"  -> {same_subject}/{len(confusions)} confuzii sunt în interiorul aceluiași subiect")

    # --- Precizie / Recall / F1 (decizie KB vs fallback) -----------------
    def prf(out_items):
        TP = sum(1 for q, _ in IN_BASE if retrieve(q, data)[2] == "database")
        FN = n_in - TP
        FP = sum(1 for q, _ in out_items if retrieve(q, data)[2] == "database")
        TN = len(out_items) - FP
        prec = TP / (TP + FP) if TP + FP else 0.0
        rec = TP / (TP + FN) if TP + FN else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        acc = (TP + TN) / (TP + TN + FP + FN)
        return prec, rec, f1, acc, TP, FP, FN, TN

    print("\n[tab:prf] Decizia binară KB vs fallback")
    for name, items in (("doar negative ușoare", OUT_EASY),
                        ("doar negative grele", OUT_HARD),
                        ("toate negativele", OUT_OF_BASE)):
        prec, rec, f1, acc, TP, FP, FN, TN = prf(items)
        print(f"  {name:<22} P={prec:.2f} R={rec:.2f} F1={f1:.2f} Acc={acc:.2f} "
              f"(TP={TP} FP={FP} FN={FN} TN={TN})")

    print("\n[tab:surse] Distribuția surselor de răspuns")
    print(f"  Baza de cunoștințe: {db_answers}/{total}  ({fmt_pct(db_answers, total)}%)")
    print(f"  Fallback generativ: {fb_answers}/{total}  ({fmt_pct(fb_answers, total)}%)")

    # --- Distribuția scorurilor -----------------------------------------
    print("\n[fig:distributie-scoruri] Statistici scoruri de similaritate")
    print(f"  În bază        -> min={min(in_scores):.2f} max={max(in_scores):.2f} medie={sum(in_scores)/len(in_scores):.2f}")
    print(f"  Negative ușoare-> min={min(easy_scores):.2f} max={max(easy_scores):.2f} medie={sum(easy_scores)/len(easy_scores):.2f}")
    print(f"  Negative grele -> min={min(hard_scores):.2f} max={max(hard_scores):.2f} medie={sum(hard_scores)/len(hard_scores):.2f}")

    # --- Analiza pragului ------------------------------------------------
    print("\n[tab:prag] Analiza pragului de relevanță")
    print(f"  {'tau':>5} | {'potr.corecte':>12} | {'fallback corect':>15} | {'total corect':>12}")
    sweep = [0.50, 0.60, 0.70, 0.78, 0.85, 0.90]
    for tau in sweep:
        c_in = 0
        for q, gold in IN_BASE:
            mid, _, src = retrieve(q, data, threshold=tau)
            if src == "database" and mid == gold:
                c_in += 1
        c_out = 0
        for q, _ in OUT_OF_BASE:
            _, _, src = retrieve(q, data, threshold=tau)
            if src == "fallback":
                c_out += 1
        tot = c_in + c_out
        print(f"  {tau:>5.2f} | {c_in:>6}/{n_in:<5} | {c_out:>7}/{n_out:<7} | {tot:>5}/{total:<6}")

    # --- Ablația componentelor de regăsire ------------------------------
    print("\n[tab:ablatie] Ablația nivelurilor de potrivire")
    print(f"  {'configuratie':<28} | {'potr.corecte':>12} | {'fallback corect':>15} | {'total corect':>12}")

    def eval_config(use_keyword: bool, use_similarity: bool) -> Tuple[int, int, int]:
        c_in = 0
        for q, gold in IN_BASE:
            mid, _, src = retrieve(q, data, use_keyword=use_keyword,
                                   use_similarity=use_similarity)
            if src == "database" and mid == gold:
                c_in += 1
        c_out = 0
        for q, _ in OUT_OF_BASE:
            _, _, src = retrieve(q, data, use_keyword=use_keyword,
                                 use_similarity=use_similarity)
            if src == "fallback":
                c_out += 1
        return c_in, c_out, c_in + c_out

    configs = [
        ("Doar potrivire exacta", False, False),
        ("Exacta + cuvinte-cheie", True, False),
        ("Exacta + similaritate de sir", False, True),
        ("Sistem complet", True, True),
    ]
    for name, uk, us in configs:
        c_in, c_out, tot = eval_config(uk, us)
        print(f"  {name:<28} | {c_in:>6}/{n_in:<5} | {c_out:>7}/{n_out:<7} | {tot:>5}/{total:<6}")

    # --- Efectul normalizării -------------------------------------------
    print("\n[tab:normalizare] Efectul stratului de normalizare")
    print(f"  {'acronim':>8} | {'fără norm.':>10} | {'cu norm.':>9}")
    for acr, phon_q, gold in NORMALIZATION_CASES:
        mid_off, _, src_off = retrieve(phon_q, data, use_replacements=False)
        mid_on, _, src_on = retrieve(phon_q, data, use_replacements=True)
        ok_off = "da" if (src_off == "database" and mid_off == gold) else "nu"
        ok_on = "da" if (src_on == "database" and mid_on == gold) else "nu"
        print(f"  {acr:>8} | {ok_off:>10} | {ok_on:>9}")

    # --- Cazuri reprezentative ------------------------------------------
    print("\n[sec:eval-cazuri] Cazuri reprezentative")
    # caz 1: potrivire corectă din bază obținută prin similaritate (scor < 1),
    # mai ilustrativă decât o potrivire exactă/keyword (scor 1.00)
    sim_correct = [
        (q, gold, retrieve(q, data)) for q, gold in IN_BASE
    ]
    sim_correct = [
        c for c in sim_correct
        if c[2][2] == "database" and c[2][0] == c[1] and c[2][1] < 1.0
    ]
    if sim_correct:
        best_case = max(sim_correct, key=lambda t: t[2][1])
        print(f"  Potrivire reușită: \"{best_case[0]}\" -> scor {best_case[2][1]:.3f}, sursa database")

    # caz 2: fallback corect cu cel mai mare scor sub prag (respins corect)
    fb_candidates = [
        (q, retrieve(q, data)) for q, _ in OUT_OF_BASE
    ]
    fb_candidates = [c for c in fb_candidates if c[1][2] == "fallback"]
    fb_case = max(fb_candidates, key=lambda t: t[1][1])
    print(f"  Fallback corect:   \"{fb_case[0]}\" -> cel mai bun scor {fb_case[1][1]:.3f} (sub prag), fallback")

    # caz 3: problematic = negativ greu acceptat GREȘIT ca potrivire din bază
    # (false positive: partajează un cuvânt-cheie cu o intrare, dar nu e acoperit)
    hard_fp = [
        (q, retrieve(q, data)) for q, _ in OUT_HARD
    ]
    hard_fp = [c for c in hard_fp if c[1][2] == "database"]
    if hard_fp:
        c = max(hard_fp, key=lambda t: t[1][1])
        print(f"  Caz problematic:   \"{c[0]}\" -> acceptat greșit ca potrivire (id {c[1][0]}, scor {c[1][1]:.3f})")
    else:
        wrong_db = [
            (q, gold, retrieve(q, data)) for q, gold in IN_BASE
        ]
        wrong_db = [c for c in wrong_db if c[2][2] == "database" and c[2][0] != c[1]]
        if wrong_db:
            c = wrong_db[0]
            print(f"  Caz problematic:   \"{c[0]}\" -> potrivit greșit cu intrarea id {c[2][0]} (corect: id {c[1]})")

    # --- Histogramă ------------------------------------------------------
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        os.makedirs("figuri", exist_ok=True)
        bins = [i / 20 for i in range(0, 21)]
        plt.figure(figsize=(8, 4.5))
        plt.hist(in_scores, bins=bins, alpha=0.6, label="Întrebări din baza de cunoștințe")
        plt.hist(easy_scores, bins=bins, alpha=0.6, label="Negative ușoare (alt domeniu)")
        plt.hist(hard_scores, bins=bins, alpha=0.6, label="Negative grele (același domeniu)")
        plt.axvline(THRESHOLD, color="red", linestyle="--", label=f"Prag τ = {THRESHOLD}")
        plt.xlabel("Scor de similaritate lexicală")
        plt.ylabel("Număr de întrebări")
        plt.title("Distribuția scorurilor de similaritate")
        plt.legend()
        plt.tight_layout()
        out_path = os.path.join("figuri", "eval_distributie_scoruri.png")
        plt.savefig(out_path, dpi=150)
        print(f"\n[OK] Histogramă salvată în {out_path}")
    except ImportError:
        print("\n[WARN] matplotlib nu este instalat; histograma nu a fost generată.")


if __name__ == "__main__":
    main()
