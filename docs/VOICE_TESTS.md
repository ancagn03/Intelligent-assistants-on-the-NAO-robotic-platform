# Voice Test Guide

This file contains simple spoken prompts for validating the current PC-based voicebot.

## Goal

Use these prompts to test three things:

- speech recognition quality
- database matching quality
- text-to-speech pronunciation quality

## Basic Concept Tests

Say these prompts naturally, as if you were asking another student.

### Microcontrollers

- Ce este un microcontroler?
- La ce folosește un microcontroler?
- Ce înseamnă em si iu?
- Ce face un timer?
- Ce este pi dabluiu em?
- Cum funcționează un a de ce?
- Ce este ji pi i o?

### Communication Protocols

- Ce este ai doi si?
- Cum funcționează es pe i?
- Ce este iu art?
- Care este diferența dintre serial și paralel?
- Ce este baud rate?
- La ce folosește protocolul ca a en?

### Embedded Systems

- Ce este un sistem embedded?
- Ce este un interrupt?
- Care este diferența dintre polling și întrerupere?
- Ce este un senzor?
- Care este diferența dintre senzor analogic și senzor digital?
- De ce are un LED nevoie de rezistor?

### Computer Architecture

- Ce este si pi iu?
- Ce este memoria cache?
- Care este diferența dintre ram și rom?
- Ce este arhitectura Harvard?

### Networking

- Care este diferența dintre ti si pi și iu di pi?
- Ce este o adresă ai pi?
- Ce face de en es?
- Ce este un router?
- Ce este un switch?
- Ce este subnet mask?

## Expected Behavior

For each prompt, check the following:

1. the spoken question is transcribed correctly or close enough to the intended meaning
2. the database returns a local answer instead of falling back to the generative model for covered topics
3. acronyms are pronounced naturally in Romanian by the TTS layer

## Pronunciation Checks

These terms are especially important to listen for in the spoken response:

- I2C
- SPI
- UART
- TCP
- UDP
- ADC
- CPU
- MCU
- GPIO
- PWM
- DNS
- IP
- CAN
- SDA
- SCL
- MOSI
- MISO

## Practical Recommendation

When testing, start with clear pronunciation and short questions. After that, repeat the same concepts in a more relaxed way, with natural pauses or slightly imperfect diction, to see how well the normalization and matching layers handle realistic speech.