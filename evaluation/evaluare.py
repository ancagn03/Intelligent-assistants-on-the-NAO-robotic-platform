"""
evaluare.py — script de evaluare pentru agentul conversațional educațional.

Generează automat rezultatele folosite în capitolul de Evaluare:
  1. Distribuția surselor de răspuns (baza de cunoștințe vs fallback)
  2. Distribuția scorurilor de similaritate față de pragul tau
  3. Analiza pragului tau (cum variază potrivirile cu pragul)
  4. Cazuri reprezentative (potrivire reușită, fallback corect, eșec)

Scriptul NU apelează serviciile Azure (STT/TTS/generativ). Lucrează direct pe
textul întrebărilor de test, ca să măsoare exclusiv comportamentul regăsirii
lexicale. Latența end-to-end și WER se măsoară separat, în interacțiune reală.

Mod de utilizare:
    1. Pune acest fișier în directorul proiectului (lângă json_db.py și database.json).
    2. Editează lista TEST_SET de mai jos cu întrebările tale de test.
    3. Rulează:  python evaluare.py
    4. Rezultatele text apar în consolă; graficele se salvează ca .png.

Dependențe: matplotlib (pip install matplotlib). Dacă matplotlib nu este
instalat, scriptul tot afișează rezultatele text și sare peste grafice.
"""

import json
from collections import Counter

from json_db import load_database, normalize_text, similarity, find_answer

# Pragul și k folosite în aplicație (din config.py).
THRESHOLD = 0.78
TOP_K = 5

# =====================================================================
# SETUL DE TEST — EDITEAZĂ AICI
#
# Fiecare element: (întrebare, eticheta_așteptată)
#   eticheta_așteptată = "database"  -> întrebare acoperită de bază
#   eticheta_așteptată = "fallback"  -> întrebare în afara bazei
#
# Pune întrebările exact cum vor fi transcrise (poți include și forme
# cu acronime fonetice, ca să testezi normalizarea).
# =====================================================================
TEST_SET = [
    ("Ce este un microcontroler?", "database"),
    ("La ce folosește un microcontroler?", "database"),
    ("Ce înseamnă MCU?", "database"),
    # ... adaugă restul întrebărilor din baza ta ...

    ("Cine a inventat primul calculator electronic?", "fallback"),
    ("Care este capitala Japoniei?", "fallback"),
    # ... adaugă restul întrebărilor din afara bazei ...
]


def best_score_for(question, data):
    """Întoarce cel mai bun scor de similaritate lexicală pentru o întrebare,
    parcurgând toate formulările din bază (după normalizare)."""
    user_norm = normalize_text(question)
    best = 0.0
    for item in data:
        for q in item["questions"]:
            s = similarity(user_norm, normalize_text(q))
            if s > best:
                best = s
    return best


def evaluate(data):
    """Rulează find_answer pe tot setul de test și colectează rezultatele."""
    rows = []
    for question, expected in TEST_SET:
        answer, source = find_answer(question, data, THRESHOLD, TOP_K)
        actual = source if source else "fallback"
        score = best_score_for(question, data)
        rows.append({
            "question": question,
            "expected": expected,
            "actual": actual,
            "score": score,
            "correct": actual == expected,
        })
    return rows


def print_source_distribution(rows):
    print("\n=== 1. Distribuția surselor de răspuns ===")
    counts = Counter(r["actual"] for r in rows)
    total = len(rows)
    for source in ("database", "fallback"):
        n = counts.get(source, 0)
        pct = 100 * n / total if total else 0
        eticheta = "baza de cunoștințe" if source == "database" else "fallback generativ"
        print(f"  {eticheta:22s}: {n:3d} / {total}  ({pct:.0f}%)")


def print_score_distribution(rows):
    print("\n=== 2. Distribuția scorurilor de similaritate ===")
    db_scores = [r["score"] for r in rows if r["expected"] == "database"]
    fb_scores = [r["score"] for r in rows if r["expected"] == "fallback"]

    def stats(label, scores):
        if not scores:
            print(f"  {label}: (fără date)")
            return
        print(f"  {label}: min={min(scores):.2f}  max={max(scores):.2f}  "
              f"medie={sum(scores)/len(scores):.2f}")

    stats("Întrebări din bază   ", db_scores)
    stats("Întrebări din afara  ", fb_scores)
    print(f"  Prag curent tau = {THRESHOLD}")


def print_threshold_analysis(rows):
    print("\n=== 3. Analiza pragului tau ===")
    print("  tau  | potriviri_corecte | fallback_corect | total_corect")
    print("  -----|-------------------|-----------------|-------------")
    for tau in (0.50, 0.60, 0.70, 0.78, 0.85, 0.90):
        correct_db = 0
        correct_fb = 0
        n_db = 0
        n_fb = 0
        for r in rows:
            score = r["score"]
            predicted = "database" if score >= tau else "fallback"
            if r["expected"] == "database":
                n_db += 1
                if predicted == "database":
                    correct_db += 1
            else:
                n_fb += 1
                if predicted == "fallback":
                    correct_fb += 1
        total_correct = correct_db + correct_fb
        total = n_db + n_fb
        print(f"  {tau:.2f} |   {correct_db:2d} / {n_db:<11d} |  {correct_fb:2d} / {n_fb:<9d} | "
              f"{total_correct:2d} / {total}")


def print_representative_cases(rows):
    print("\n=== 4. Cazuri reprezentative ===")

    success = next((r for r in rows
                    if r["expected"] == "database" and r["correct"]), None)
    good_fb = next((r for r in rows
                    if r["expected"] == "fallback" and r["correct"]), None)
    failure = next((r for r in rows if not r["correct"]), None)

    def show(title, r):
        if not r:
            print(f"  {title}: (niciun caz găsit)")
            return
        print(f"  {title}:")
        print(f"     întrebare: „{r['question']}”")
        print(f"     scor max : {r['score']:.2f}  (prag {THRESHOLD})")
        print(f"     sursă    : {r['actual']}  (așteptat: {r['expected']})")

    show("Potrivire reușită din bază", success)
    show("Fallback activat corect   ", good_fb)
    show("Caz problematic           ", failure)


def make_plots(rows):
    """Generează graficele (dacă matplotlib e disponibil)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("\n[matplotlib indisponibil — graficele au fost sărite. "
              "Instalează cu: pip install matplotlib]")
        return

    # Grafic 1: distribuția scorurilor, colorate pe categorie, cu pragul marcat
    db_scores = [r["score"] for r in rows if r["expected"] == "database"]
    fb_scores = [r["score"] for r in rows if r["expected"] == "fallback"]

    plt.figure(figsize=(7, 4))
    plt.hist([db_scores, fb_scores], bins=10, range=(0, 1),
             label=["Din baza de cunoștințe", "În afara bazei"],
             color=["#1D9E75", "#D85A30"])
    plt.axvline(THRESHOLD, color="black", linestyle="--",
                label=f"Prag tau = {THRESHOLD}")
    plt.xlabel("Scor de similaritate lexicală")
    plt.ylabel("Număr de întrebări")
    plt.legend()
    plt.tight_layout()
    plt.savefig("eval_distributie_scoruri.png", dpi=150)
    print("\n[grafic salvat: eval_distributie_scoruri.png]")

    # Grafic 2: analiza pragului — acuratețe totală în funcție de tau
    taus = [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.78, 0.80, 0.85, 0.90]
    accuracies = []
    for tau in taus:
        correct = 0
        for r in rows:
            predicted = "database" if r["score"] >= tau else "fallback"
            if predicted == r["expected"]:
                correct += 1
        accuracies.append(100 * correct / len(rows) if rows else 0)

    plt.figure(figsize=(7, 4))
    plt.plot(taus, accuracies, marker="o", color="#185FA5")
    plt.axvline(THRESHOLD, color="black", linestyle="--",
                label=f"Prag ales = {THRESHOLD}")
    plt.xlabel("Prag tau")
    plt.ylabel("Acuratețe globală (%)")
    plt.legend()
    plt.tight_layout()
    plt.savefig("eval_analiza_prag.png", dpi=150)
    print("[grafic salvat: eval_analiza_prag.png]")


def main():
    data = load_database("database.json")
    rows = evaluate(data)

    print_source_distribution(rows)
    print_score_distribution(rows)
    print_threshold_analysis(rows)
    print_representative_cases(rows)
    make_plots(rows)

    # Salvează și un fișier JSON cu rezultatele brute, pentru referință.
    with open("eval_rezultate.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    print("\n[rezultate brute salvate: eval_rezultate.json]")


if __name__ == "__main__":
    main()
