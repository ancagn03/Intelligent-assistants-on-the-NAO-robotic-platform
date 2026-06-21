# Documentation

This folder contains configuration templates and testing documentation for the thesis system.

## Files

### `CONFIG_TEMPLATE.py`
Template configuration file showing all available settings and their defaults.

**How to use**:
1. Copy this file to `config.py` in the root directory
2. Fill in your Azure credentials and other settings
3. `config.py` is gitignored and should never be committed to version control

**Key settings**:
- **Azure Speech Services**: `AZURE_KEY`, `AZURE_REGION`
- **Speech Recognition**: `STT_LANGUAGE`, `TTS_VOICE`
- **Azure OpenAI**: `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_MODEL`
- **Retrieval**: `SIMILARITY_THRESHOLD` (0.78), `TOP_K_RESULTS` (5)
- **Output**: `OUTPUT_MODE` (`local` or `nao`)
- **NAO Robot**: `NAO_IP`, `NAO_SSH_PORT`, `NAO_QI_PORT`, `NAO_USERNAME`, `NAO_PASSWORD`

### `VOICE_TESTS.md`
Documentation of the test set used for voice evaluation and system testing.

Contains:
- Questions covered by the knowledge base
- Questions outside the knowledge base (for fallback testing)
- Technical acronyms for normalization testing
- Categories: microcontrollers, communication protocols, edge cases

## Architecture Documentation

In the root directory:
- **`README.md`**: Project overview and quick start
- **`THESIS_ARCHITECTURE.md`**: Academic description of system architecture and contribution
- **`SETUP.md`**: Installation and setup instructions

## Related Folders

- **`../evaluation/`**: Evaluation scripts and results
- **`../audio/`**: Speech recognition (STT) and synthesis (TTS) modules
- **`../nlp/`**: Natural language processing and generative fallback
- **`../nao/`**: NAO robot integration modules
