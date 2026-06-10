from __future__ import annotations

import os
import platform
import socket
import subprocess
import tempfile
from typing import Optional

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from config import (
    get_missing_required_settings,
    is_valid_output_mode,
    OUTPUT_MODE,
    SIMILARITY_THRESHOLD,
    TOP_K_RESULTS,
)

from audio.azure_stt import MICROPHONE_SOURCE, transcribe
from audio.azure_tts import synthesize_text_to_file
from json_db import Database, load_database, find_answer, normalize_text
from nao.output_router import deliver_audio_response
from nao.robot_intro import stand_up_and_greet
from nlp.gen_api import generate_response


DATABASE_PATH = "database.json"
STOP_COMMAND = "stop"
# Fraze care opresc aplicația (verificate fără diacritice, cu spații normalizate).
STOP_PHRASES = (
    "stop",
    "multumesc asta a fost tot",
    "multumesc asta e tot",
    "asta e tot multumesc",
    "asta a fost tot",
    "la revedere",
    "inchide aplicatia",
    "opreste aplicatia",
    "gata multumesc",
)

# Mesaj rostit după fiecare răspuns.
FOLLOW_UP_MESSAGE = "Te mai pot ajuta cu ceva?"
# Mesaj rostit la închiderea aplicației.
GOODBYE_MESSAGE = "Cu plăcere! O zi bună!"


def play_audio_file(file_path: str) -> None:
    system_name = platform.system()

    try:
        if system_name == "Windows":
            os.startfile(file_path)
        elif system_name == "Darwin":
            subprocess.run(["afplay", file_path], check=False)
        else:
            subprocess.run(["xdg-open", file_path], check=False)
    except Exception as e:
        print(f"Eroare la redarea fișierului audio: {e}")


def validate_runtime_configuration() -> bool:
    missing_settings = get_missing_required_settings()
    if not missing_settings:
        if is_valid_output_mode():
            return True

        print("OUTPUT_MODE trebuie să fie 'local' sau 'nao'.")
        return False

    for setting_name in missing_settings:
        print(f"Lipsește {setting_name} din config.py sau din variabilele de mediu.")

    return False


def load_local_database(path: str) -> Optional[Database]:
    try:
        return load_database(path)
    except FileNotFoundError:
        print(f"[ERROR] Fișierul bazei de date nu există: {path}")
    except Exception as exc:
        print(f"[ERROR] Nu am putut încărca baza de date: {exc}")

    return None


def should_stop(user_text: str) -> bool:
    normalized = normalize_text(user_text)
    return any(phrase in normalized for phrase in STOP_PHRASES)


def resolve_response(user_text: str, data: Database) -> tuple[str, str]:
    response, source = find_answer(user_text, data, threshold=SIMILARITY_THRESHOLD, k=TOP_K_RESULTS)

    if response is not None:
        return response, source

    print("[INFO] Nu am găsit în baza de date. Folosesc OpenAI API...")
    return generate_response(user_text), "openai"


def build_audio_response(response_text: str) -> Optional[str]:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        output_file = tmp.name

    return synthesize_text_to_file(response_text, output_file)


def speak(text: str) -> None:
    """Sintetizează un text și îl livrează prin canalul audio configurat."""
    audio_file = build_audio_response(text)

    if not audio_file:
        print("[ERROR] Nu am putut genera audio.")
        return

    try:
        deliver_audio_response(audio_file, play_audio_file)
    except Exception as exc:
        print(f"[ERROR] Nu am putut livra audio: {exc}")


def run_voicebot_loop(data: Database) -> None:
    print("Voicebot local pornit.")
    print(f"[INFO] Mod ieșire audio: {OUTPUT_MODE}")
    print("Spune o întrebare sau spune 'stop' pentru ieșire.")

    prompt_before_listen = False

    while True:
        if prompt_before_listen:
            print(f"[BOT] {FOLLOW_UP_MESSAGE}")
            speak(FOLLOW_UP_MESSAGE)

        print("\n[INFO] Pornesc recunoașterea vocală...")
        user_text = transcribe(MICROPHONE_SOURCE)

        if not user_text:
            print("[WARN] Nu s-a recunoscut nimic.")
            prompt_before_listen = False
            continue

        print(f"[USER] {user_text}")

        if should_stop(user_text):
            print("[INFO] Oprire aplicație.")
            speak(GOODBYE_MESSAGE)
            break

        response, source = resolve_response(user_text, data)

        print(f"[BOT - {source}] {response}")

        speak(response)

        prompt_before_listen = True


def is_nao_reachable() -> bool:
    from config import NAO_IP, NAO_SSH_PORT
    try:
        with socket.create_connection((NAO_IP, NAO_SSH_PORT), timeout=3):
            return True
    except OSError:
        return False


def main() -> None:
    if not validate_runtime_configuration():
        return

    if OUTPUT_MODE == "nao":
        if is_nao_reachable():
            stand_up_and_greet()
        else:
            from config import NAO_IP, NAO_SSH_PORT
            print(f"[WARN] NAO not reachable at {NAO_IP}:{NAO_SSH_PORT}, falling back to local output.")

    data = load_local_database(DATABASE_PATH)
    if data is None:
        return

    run_voicebot_loop(data)


if __name__ == "__main__":
    main()