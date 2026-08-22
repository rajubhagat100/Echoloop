# EchoLoop Voice Test Corpus

This directory contains audio files used for testing the voice capabilities of EchoLoop and its target conversational agents.

## Directory Structure

- `generated/` - Contains synthetic/AI-generated audio used for deterministic, repeatable testing.
- `real/` - Contains real-world human recordings used to test the system against realistic background noise, hesitations, and acoustic variability.

## Metadata

### Generated Voices
- **voice_01_frustrated_fast_interrupting.wav**
  - **Source**: Generated (TTS)
  - **Scenario**: Frustrated customer speaking quickly and interrupting.
  - **Purpose**: Stress-test ASR handling of fast speech and overlap.
  - **Format**: WAV (PCM)
- **voice_02_hesitant_noisy_realworld.wav**
  - **Source**: Generated (TTS + noise overlay)
  - **Scenario**: Hesitant user speaking in a noisy environment.
  - **Purpose**: Test noise robustness and pause handling.
  - **Format**: WAV (PCM)

### Real Voices
- **voice_03_hesitant_noisy_realworld.wav**
  - **Source**: Real
  - **Scenario**: Real-world recording of a hesitant user in a noisy environment.
  - **Purpose**: End-to-end benchmark against real acoustic variability.
  - **Format**: WAV (PCM)

## Adding New WAV Files
1. Place new audio files into either `generated/` or `real/` depending on their source.
2. Ensure no personal or sensitive information (PII) is present in the `real/` recordings.
3. Update this README with the new file's metadata.
4. Use descriptive filenames indicating the scenario and acoustic properties (e.g., `voice_04_angry_echo.wav`).
