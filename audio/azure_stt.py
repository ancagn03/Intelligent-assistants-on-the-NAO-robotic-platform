from __future__ import annotations

from typing import Optional

import azure.cognitiveservices.speech as speechsdk
from config import AZURE_KEY, AZURE_REGION, STT_LANGUAGE


MICROPHONE_SOURCE = "microphone"


# Termeni tehnici (în special englezești) care orientează recunoașterea vocală
# atunci când limba este ro-RO. Reduc transcrierile fonetice greșite.
#
# Includem și formele flexionate frecvente: pe ro-RO, Azure desparte adesea
# „microcontroler" în „micro controler", iar formele articulate/genitiv
# („microcontrolerul", „microcontrolerului") sunt cele mai problematice.
TECH_PHRASES = [
    # Forme de bază și flexionate ale termenilor compuși românești.
    "microcontroler", "microcontrolerul", "microcontrolerului",
    "microcontrolere", "microcontrolerele",
    "microprocesor", "microprocesorul", "microprocesorului",
    "temporizator", "temporizatorul", "întrerupere", "magistrala",
    # Acronime și termeni englezești.
    "GPIO", "ADC", "PWM", "I2C", "SPI",
    "UART", "TCP", "UDP", "IP", "DNS", "CAN", "CPU", "LED", "EEPROM",
    "RAM", "ROM", "Flash", "cache", "router", "switch", "timer", "polling",
    "embedded", "watchdog", "bootloader", "baud rate", "Von Neumann",
    "Harvard", "MOSI", "MISO", "SCK", "SDA", "SCL",
]


def _build_speech_config() -> speechsdk.SpeechConfig:
    speech_config = speechsdk.SpeechConfig(
        subscription=AZURE_KEY,
        region=AZURE_REGION,
    )

    speech_config.speech_recognition_language = STT_LANGUAGE
    # Dezactivează mascarea „vulgarităților": cuvinte românești precum „Cum"
    # sunt altfel înlocuite cu *** de filtrul implicit al Azure.
    speech_config.set_profanity(speechsdk.ProfanityOption.Raw)
    return speech_config


def transcribe(source: str = MICROPHONE_SOURCE) -> Optional[str]:
    try:
        speech_config = _build_speech_config()

        if source == MICROPHONE_SOURCE:
            audio_config = speechsdk.AudioConfig(use_default_microphone=True)
        else:
            audio_config = speechsdk.AudioConfig(filename=source)

        recognizer = speechsdk.SpeechRecognizer(
            speech_config=speech_config,
            audio_config=audio_config,
        )

        phrase_list = speechsdk.PhraseListGrammar.from_recognizer(recognizer)
        for phrase in TECH_PHRASES:
            phrase_list.addPhrase(phrase)

        result = recognizer.recognize_once_async().get()

        if result.reason == speechsdk.ResultReason.RecognizedSpeech:
            recognized_text = result.text.strip()
            return recognized_text or None

        if result.reason == speechsdk.ResultReason.NoMatch:
            print("[WARN] No speech recognized.")
            return None

        if result.reason == speechsdk.ResultReason.Canceled:
            details = result.cancellation_details
            print(f"[ERROR] Recognition canceled: {details.reason}")
            return None

        print(f"[WARN] Unexpected STT result: {result.reason}")
        return None
    except Exception as exc:
        print(f"[ERROR] STT failed: {exc}")
        return None