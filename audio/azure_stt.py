from __future__ import annotations

from typing import Optional

import azure.cognitiveservices.speech as speechsdk
from config import AZURE_KEY, AZURE_REGION, STT_LANGUAGE


MICROPHONE_SOURCE = "microphone"


def _build_speech_config() -> speechsdk.SpeechConfig:
    speech_config = speechsdk.SpeechConfig(
        subscription=AZURE_KEY,
        region=AZURE_REGION,
    )

    speech_config.speech_recognition_language = STT_LANGUAGE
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