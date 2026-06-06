# Romanian Technical Voicebot

This repository is a prototype Romanian-language voice assistant built for a thesis project. It combines:

- a local JSON knowledge base for deterministic answers,
- Azure Speech-to-Text for voice input,
- Azure Text-to-Speech for voice output,
- Azure OpenAI as a fallback when the local database cannot answer.

## Implemented features

- Speech recognition from microphone audio using Azure Speech Services.
- Local answer search in `database.json` with normalization and similarity matching.
- Keyword matching and exact question matching for robust local retrieval.
- OpenAI fallback via Azure OpenAI responses when the local database does not have a good answer.
- Speech synthesis of the final response into WAV audio.
- Local playback on the PC, plus optional NAO robot delivery support through `OUTPUT_MODE`.

## Core architecture

- `main.py`
  - orchestrates startup, configuration validation, database loading, voice loop, response selection, and audio delivery.
- `config.py`
  - reads runtime settings from environment variables or uses code defaults.
  - includes Azure credentials, Azure region, STT/TTS voice settings, output mode, and NAO connection parameters.
- `json_db.py`
  - loads the local knowledge base and implements text normalization, replacement rules, keyword search, and fuzzy matching.
- `audio/azure_stt.py`
  - wraps Azure Speech-to-Text to transcribe either microphone audio or a WAV file.
- `audio/azure_tts.py`
  - wraps Azure Text-to-Speech and generates a WAV file.
  - includes pronunciation mapping for technical acronyms (I2C, SPI, UART, TCP, UDP, DNS, IP, etc.) to improve Romanian speech output.
- `nlp/gen_api.py`
  - sends unanswered questions to Azure OpenAI and returns a clean generated response.
- `nao/output_router.py`
  - routes audio playback either locally or to a NAO robot, depending on `OUTPUT_MODE`.
- `database.json`
  - contains the local Romanian technical Q&A knowledge base.

## How the project works

1. `main.py` validates runtime configuration.
2. It loads the local knowledge base from `database.json`.
3. It enters a microphone-driven interaction loop.
4. It transcribes user speech using Azure STT.
5. It normalizes the recognized text and searches the local database.
6. If a matching answer is found, it uses that answer.
7. If the database does not contain a good match, it calls Azure OpenAI.
8. The chosen response is converted to speech with Azure TTS.
9. The resulting WAV file is played locally or delivered to the NAO robot.
10. The loop continues until the user says `stop`.

## Dependencies

The project dependencies are listed in `requirements.txt`:

- `azure-cognitiveservices-speech`
- `openai`
- `paramiko`

Install them with:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

### Required values

The application expects the following settings to be available from environment variables or `config.py` defaults:

- `AZURE_KEY`
- `AZURE_REGION`
- `STT_LANGUAGE`
- `TTS_VOICE`
- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_MODEL`
- `OUTPUT_MODE`
- `NAO_IP`
- `NAO_SSH_PORT`
- `NAO_QI_PORT`
- `NAO_USERNAME`
- `NAO_PASSWORD`
- `NAO_REMOTE_AUDIO_PATH`

### Output mode

The current code reads `OUTPUT_MODE` from configuration and supports:

- `local` — play the response WAV file on the PC
- `nao` — send the WAV file to the NAO robot and play it there

> In the current implementation, the default output mode is `nao` if `OUTPUT_MODE` is not set. For PC testing, set `OUTPUT_MODE=local`.

### Running the application

Run the voicebot with:

```bash
python3 main.py
```

Then speak a question into the microphone. To stop the program, say `stop`.

## Local knowledge base

- `database.json` is the local technical Q&A knowledge base.
- `json_db.py` normalizes user text by removing diacritics, punctuation, and repeated spaces.
- It also replaces common speech-recognition variants of technical terms, such as `ai tu si` → `i2c` and `u art` → `uart`.
- Matching is performed by exact normalized string comparison, keyword inclusion, and fuzzy similarity.
- A similarity threshold of `0.78` decides whether a fuzzy match is accepted.

## Azure integrations

- `audio/azure_stt.py` performs speech recognition with Azure Speech-to-Text.
- `audio/azure_tts.py` performs speech synthesis with Azure Text-to-Speech.
- `nlp/gen_api.py` sends fallback questions to Azure OpenAI and strips emoji from the generated text.

## NAO support

- `nao/file_transfer.py` and `nao/audio_player.py` support sending audio to a NAO robot.
- `nao/robot_intro.py` performs a startup routine that can wake the robot, stand it up, and say a greeting before the question loop.
- `nao/robot_intro.py` uses SSH as a fallback when the local `naoqi` module is unavailable.
- This path is only active when `OUTPUT_MODE` is set to `nao`.
- The NAO support is currently optional and requires a configured robot network connection.

## Limitations and notes

- The project is a prototype and not production-ready.
- `config.py` currently contains code defaults; for a cleaner public repository, secrets should be removed from tracked files and provided through environment variables.
- Temporary audio files are created during execution and are not cleaned up automatically.
- There are no command-line flags implemented for `main.py`; behavior is controlled through configuration.
- The application depends on Azure services and network access.
- Microphone access is required for voice input.

## Summary

This project implements a hybrid Romanian voice assistant prototype that prioritizes local database responses and falls back to Azure OpenAI when needed. It demonstrates voice input, local retrieval, generative fallback, speech output, and optional robot support in a thesis-oriented application.
