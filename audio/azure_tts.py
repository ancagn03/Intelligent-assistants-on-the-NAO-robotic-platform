from __future__ import annotations

import azure.cognitiveservices.speech as speechsdk
import re

from config import AZURE_KEY, AZURE_REGION, TTS_VOICE


TTS_PRONUNCIATIONS = {
    "I2C": "ai scuer si",
    "SPI": "es pe i",
    "UART": "iu art",
    "TCP": "ti si pi",
    "UDP": "iu di pi",
    "DNS": "de en es",
    "IP": "ai pi",
    "CAN": "can",
    "ADC": "a de ce",
    "CPU": "si pi iu",
    "MCU": "em si iu",
    "GPIO": "gi pi ai o",
    "PWM": "pi dabluiu em",
    "SDA": "es de a",
    "SCL": "es si el",
    "MOSI": "mo si",
    "MISO": "mi so",
    "SCK": "es si che",
    "LED": "led",
    "EEPROM": "i i prom",
}


def _build_speech_config() -> speechsdk.SpeechConfig:
    speech_config = speechsdk.SpeechConfig(
        subscription=AZURE_KEY,
        region=AZURE_REGION,
    )

    speech_config.speech_synthesis_voice_name = TTS_VOICE
    return speech_config


def _prepare_text_for_tts(text: str) -> str:
    normalized_text = text

    for acronym, pronunciation in TTS_PRONUNCIATIONS.items():
        normalized_text = re.sub(
            rf"\b{re.escape(acronym)}\b",
            pronunciation,
            normalized_text,
            flags=re.IGNORECASE,
        )

    return normalized_text


def synthesize_text_to_file(text: str, output_file: str = "response.wav") -> str | None:
    try:
        speech_config = _build_speech_config()

        audio_config = speechsdk.audio.AudioOutputConfig(filename=output_file)

        synthesizer = speechsdk.SpeechSynthesizer(
            speech_config=speech_config,
            audio_config=audio_config,
        )

        if "<speak" in text.lower():
            result = synthesizer.speak_ssml_async(text).get()
        else:
            prepared_text = _prepare_text_for_tts(text)
            result = synthesizer.speak_text_async(prepared_text).get()

        if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
            return output_file

        print(f"[ERROR] TTS failed: {result.reason}")
        return None
    except Exception as exc:
        print(f"[ERROR] TTS failed: {exc}")
        return None