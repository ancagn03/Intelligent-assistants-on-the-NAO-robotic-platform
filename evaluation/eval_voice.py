"""Harness de măsurare a latenței și a acurateței transcrierii (WER).

Spre deosebire de ``eval_retrieval.py`` (care rulează complet local), acest
script execută fluxul real și are nevoie de:

  * credentiale Azure valide în ``.env`` / ``config.py`` (STT + TTS);
  * un microfon funcțional;
  * opțional, robotul NAO configurat (pentru ``OUTPUT_MODE=nao``).

Pentru fiecare întrebare din setul de test, scriptul:
  1. afișează textul de referință și așteaptă să fie citit cu voce tare;
  2. cronometrează etapele pipeline-ului (STT, regăsire, componentă generativă,
     TTS, transfer + redare);
  3. calculează WER între transcrierea Azure și textul de referință.

La final afișează:
  * tabelul de latență pe etape (medie + abatere standard) -> tab:latenta;
  * tabelul WER pe categorii -> tab:wer.

Rulare:
    python eval_voice.py

Notă: rândul „Transfer și redare pe robot" include și pornirea redării; în mod
``local`` el reflectă doar deschiderea fișierului audio.
"""

from __future__ import annotations

import re
import statistics
import time
import unicodedata
from typing import Dict, List, Optional, Tuple

from dotenv import load_dotenv

# Încarcă variabilele din .env înainte de importurile care citesc config.py.
load_dotenv()

from audio.azure_stt import MICROPHONE_SOURCE, transcribe
from audio.azure_tts import synthesize_text_to_file
from json_db import find_answer, load_database
from nlp.gen_api import generate_response

try:
    from config import OUTPUT_MODE, SIMILARITY_THRESHOLD, TOP_K_RESULTS
except Exception:  # pragma: no cover - fallback dacă config lipsește
    OUTPUT_MODE, SIMILARITY_THRESHOLD, TOP_K_RESULTS = "local", 0.78, 5

# Reutilizăm exact setul de test din evaluarea lexicală, ca sursă unică.
from eval_retrieval import IN_BASE, OUT_OF_BASE

DATABASE_PATH = "database.json"


# ---------------------------------------------------------------------------
# WER
# ---------------------------------------------------------------------------

def _tokens(text: str) -> List[str]:
    text = text.lower().strip()
    text = "".join(
        c for c in unicodedata.normalize("NFD", text)
        if unicodedata.category(c) != "Mn"
    )
    text = re.sub(r"[^\w\s]", "", text)
    return text.split()


def word_error_rate(reference: str, hypothesis: str) -> float:
    """WER = (S + D + I) / N, prin distanță de editare la nivel de cuvânt."""

    ref = _tokens(reference)
    hyp = _tokens(hypothesis)
    n = len(ref)
    if n == 0:
        return 0.0 if not hyp else 1.0

    # programare dinamică (Levenshtein pe cuvinte)
    d = [[0] * (len(hyp) + 1) for _ in range(len(ref) + 1)]
    for i in range(len(ref) + 1):
        d[i][0] = i
    for j in range(len(hyp) + 1):
        d[0][j] = j
    for i in range(1, len(ref) + 1):
        for j in range(1, len(hyp) + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            d[i][j] = min(
                d[i - 1][j] + 1,      # ștergere
                d[i][j - 1] + 1,      # inserare
                d[i - 1][j - 1] + cost,  # substituire
            )
    return d[len(ref)][len(hyp)] / n


# ---------------------------------------------------------------------------
# Cronometrarea unei singure întrebări
# ---------------------------------------------------------------------------

def play_local(file_path: str) -> None:
    import os
    import platform
    import subprocess

    system_name = platform.system()
    if system_name == "Windows":
        os.startfile(file_path)
    elif system_name == "Darwin":
        subprocess.run(["afplay", file_path], check=False)
    else:
        subprocess.run(["xdg-open", file_path], check=False)


def run_one(reference: str, data) -> Optional[Dict[str, object]]:
    input(f"\n>>> Citește cu voce tare:  \"{reference}\"\n    (Enter pentru a începe înregistrarea) ")

    t0 = time.perf_counter()
    user_text = transcribe(MICROPHONE_SOURCE)
    t1 = time.perf_counter()
    if not user_text:
        print("[WARN] Nu s-a recunoscut nimic. Sar peste această întrebare.")
        return None
    print(f"[STT] {user_text}")

    t2 = time.perf_counter()
    response, source = find_answer(
        user_text, data, threshold=SIMILARITY_THRESHOLD, k=TOP_K_RESULTS
    )
    t3 = time.perf_counter()

    gen_ms = None
    if response is None:
        t4 = time.perf_counter()
        response = generate_response(user_text)
        t5 = time.perf_counter()
        gen_ms = (t5 - t4) * 1000.0
        source = "fallback"

    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        out_file = tmp.name

    t6 = time.perf_counter()
    audio_file = synthesize_text_to_file(response, out_file)
    t7 = time.perf_counter()

    transfer_ms = None
    if audio_file:
        from nao.output_router import deliver_audio_response
        t8 = time.perf_counter()
        try:
            deliver_audio_response(audio_file, play_local)
        except Exception as exc:
            print(f"[ERROR] livrare audio: {exc}")
        t9 = time.perf_counter()
        transfer_ms = (t9 - t8) * 1000.0

    return {
        "reference": reference,
        "hypothesis": user_text,
        "source": "database" if source == "database" else "fallback",
        "wer": word_error_rate(reference, user_text),
        "stt_ms": (t1 - t0) * 1000.0,
        "retrieval_ms": (t3 - t2) * 1000.0,
        "gen_ms": gen_ms,
        "tts_ms": (t7 - t6) * 1000.0,
        "transfer_ms": transfer_ms,
    }


# ---------------------------------------------------------------------------
# Agregare și rapoarte
# ---------------------------------------------------------------------------

def mean_std(values: List[float]) -> Tuple[float, float]:
    vals = [v for v in values if v is not None]
    if not vals:
        return 0.0, 0.0
    m = statistics.mean(vals)
    s = statistics.stdev(vals) if len(vals) > 1 else 0.0
    return m, s


def report(results: List[Dict[str, object]]) -> None:
    def col(key):
        return [r[key] for r in results if r[key] is not None]

    stt = mean_std(col("stt_ms"))
    retr = mean_std(col("retrieval_ms"))
    gen = mean_std(col("gen_ms"))
    tts = mean_std(col("tts_ms"))
    tr = mean_std(col("transfer_ms"))

    print("\n" + "=" * 70)
    print(f"[tab:latenta] Latența pe etape (mod ieșire: {OUTPUT_MODE})")
    print(f"  {'Etapă':<45}{'medie(ms)':>12}{'std(ms)':>10}")
    print(f"  {'STT (captare + transcriere)':<45}{stt[0]:>12.0f}{stt[1]:>10.0f}")
    print(f"  {'Regăsire (normalizare + potrivire)':<45}{retr[0]:>12.0f}{retr[1]:>10.0f}")
    print(f"  {'Componentă generativă (când e activată)':<45}{gen[0]:>12.0f}{gen[1]:>10.0f}")
    print(f"  {'Sinteză vocală (TTS)':<45}{tts[0]:>12.0f}{tts[1]:>10.0f}")
    print(f"  {'Transfer + redare':<45}{tr[0]:>12.0f}{tr[1]:>10.0f}")

    db = [r for r in results if r["source"] == "database"]
    fb = [r for r in results if r["source"] == "fallback"]

    def total(rows, with_gen):
        totals = []
        for r in rows:
            t = (r["stt_ms"] or 0) + (r["retrieval_ms"] or 0) + (r["tts_ms"] or 0) + (r["transfer_ms"] or 0)
            if with_gen:
                t += (r["gen_ms"] or 0)
            totals.append(t)
        return mean_std(totals)

    if db:
        td = total(db, with_gen=False)
        print(f"  {'TOTAL, răspuns din bază':<45}{td[0]:>12.0f}{td[1]:>10.0f}")
    if fb:
        tf = total(fb, with_gen=True)
        print(f"  {'TOTAL, răspuns prin fallback':<45}{tf[0]:>12.0f}{tf[1]:>10.0f}")

    # --- WER ---------------------------------------------------------------
    def wer_block(rows):
        if not rows:
            return 0.0, 0, 0
        wers = [r["wer"] for r in rows]
        perfect = sum(1 for r in rows if r["wer"] == 0.0)
        return statistics.mean(wers) * 100.0, perfect, len(rows)

    in_base = [r for r in results if r.get("category") == "in_base"]
    out_base = [r for r in results if r.get("category") == "out_base"]

    print("\n[tab:wer] Acuratețea transcrierii (Word Error Rate)")
    print(f"  {'Categorie':<35}{'WER %':>10}{'corecte':>12}")
    wi = wer_block(in_base)
    wo = wer_block(out_base)
    wg = wer_block(results)
    print(f"  {'Acoperite de baza de cunoștințe':<35}{wi[0]:>10.1f}{f'{wi[1]}/{wi[2]}':>12}")
    print(f"  {'În afara bazei':<35}{wo[0]:>10.1f}{f'{wo[1]}/{wo[2]}':>12}")
    print(f"  {'Global':<35}{wg[0]:>10.1f}{f'{wg[1]}/{wg[2]}':>12}")


def main() -> None:
    data = load_database(DATABASE_PATH)
    items = (
        [(q, "in_base") for q, _ in IN_BASE]
        + [(q, "out_base") for q, _ in OUT_OF_BASE]
    )

    print("Harness de măsurare latență + WER.")
    print(f"Mod ieșire: {OUTPUT_MODE}. Set de test: {len(items)} întrebări.")
    print("Citește fiecare întrebare clar, în limba română.")

    results: List[Dict[str, object]] = []
    for reference, category in items:
        r = run_one(reference, data)
        if r is not None:
            r["category"] = category
            results.append(r)
            print(
                f"    sursă={r['source']:<8} WER={r['wer']*100:5.1f}%  "
                f"STT={r['stt_ms']:.0f}ms regăsire={r['retrieval_ms']:.0f}ms "
                f"TTS={r['tts_ms']:.0f}ms"
            )

    if results:
        report(results)
    else:
        print("Niciun rezultat înregistrat.")


if __name__ == "__main__":
    main()
