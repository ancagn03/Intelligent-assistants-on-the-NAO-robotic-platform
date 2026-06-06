"""
Configuration template file.
Copy this to config.py and fill in your actual values.
IMPORTANT: config.py is gitignored and should never be committed to version control.
"""
import os


def _get_setting(name: str, default: str = "") -> str:
    value = os.getenv(name, default)
    return value.strip() if isinstance(value, str) else default


# Azure Speech Services API Key
# Get this from: https://portal.azure.com/
AZURE_KEY = _get_setting(
    "AZURE_KEY",
    "YOUR_AZURE_SPEECH_KEY_HERE",
)
AZURE_REGION = _get_setting("AZURE_REGION", "germanywestcentral")

# Speech Recognition Language
STT_LANGUAGE = _get_setting("STT_LANGUAGE", "ro-RO")
TTS_VOICE = _get_setting("TTS_VOICE", "ro-RO-EmilNeural")

# Azure OpenAI API Configuration
# Get these from: https://portal.azure.com/
AZURE_OPENAI_API_KEY = _get_setting(
    "AZURE_OPENAI_API_KEY",
    "YOUR_AZURE_OPENAI_API_KEY_HERE",
)
AZURE_OPENAI_ENDPOINT = _get_setting(
    "AZURE_OPENAI_ENDPOINT",
    "https://YOUR_RESOURCE_NAME.openai.azure.com/",
)
AZURE_OPENAI_MODEL = _get_setting("AZURE_OPENAI_MODEL", "gpt-4o")

# Similarity threshold for database matching (0.0 - 1.0)
# Lower values = more permissive matching
SIMILARITY_THRESHOLD = float(_get_setting("SIMILARITY_THRESHOLD", "0.78"))

# Number of top candidates to consider before applying threshold
# k = 5 means consider the best 5 matches
TOP_K_RESULTS = int(_get_setting("TOP_K_RESULTS", "5"))

# Output mode: 'local' or 'nao'
OUTPUT_MODE = _get_setting("OUTPUT_MODE", "local").lower()

# NAO Robot Configuration
NAO_IP = _get_setting("NAO_IP", "192.168.1.9")
NAO_SSH_PORT = int(_get_setting("NAO_SSH_PORT", "22"))
NAO_QI_PORT = int(_get_setting("NAO_QI_PORT", "9559"))
NAO_USERNAME = _get_setting("NAO_USERNAME", "nao")
NAO_PASSWORD = _get_setting("NAO_PASSWORD", "nao")
NAO_REMOTE_AUDIO_PATH = _get_setting("NAO_REMOTE_AUDIO_PATH", "/home/nao/response.wav")


def get_missing_required_settings() -> list[str]:
    missing = []

    if not AZURE_KEY:
        missing.append("AZURE_KEY")
    if not AZURE_OPENAI_API_KEY:
        missing.append("AZURE_OPENAI_API_KEY")
    if not AZURE_OPENAI_ENDPOINT:
        missing.append("AZURE_OPENAI_ENDPOINT")
    if not AZURE_OPENAI_MODEL:
        missing.append("AZURE_OPENAI_MODEL")

    return missing


def is_valid_output_mode() -> bool:
    return OUTPUT_MODE in ["local", "nao"]
