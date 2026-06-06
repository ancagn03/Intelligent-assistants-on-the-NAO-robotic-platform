# Setup Instructions

## Prerequisites
- Python 3.9+
- Azure account with:
  - Speech Services API key
  - OpenAI API key and endpoint

## Installation

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd Disertatie
```

### 2. Create a Python virtual environment
```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure API Keys

#### Option A: Using environment variables (Recommended)
1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
2. Edit `.env` and fill in your actual API keys:
   ```bash
   nano .env  # or use your preferred editor
   ```

#### Option B: Using config.py
1. Copy the example configuration:
   ```bash
   cp config.example.py config.py
   ```
2. Edit `config.py` and replace placeholder values with your actual credentials:
   ```python
   AZURE_KEY = "your_actual_key_here"
   AZURE_OPENAI_API_KEY = "your_actual_key_here"
   # ... etc
   ```

### 5. Test the setup
```bash
python main.py
```

## Required Configuration

### Azure Speech Services
- Get your API key from: https://portal.azure.com/
- Create a Speech resource in Azure
- Copy the key and region

### Azure OpenAI
- Get your API key and endpoint from: https://portal.azure.com/
- Create an OpenAI resource in Azure
- Set the model name (e.g., "gpt-4o")

### NAO Robot (Optional)
- If using NAO robot output mode, configure:
  - NAO_IP: Robot's IP address
  - NAO_SSH_PORT: SSH port (default: 22)
  - NAO_QI_PORT: QI framework port (default: 9559)
  - NAO_USERNAME: Robot username (default: nao)
  - NAO_PASSWORD: Robot password

## Output Modes

- **local**: Plays audio locally on your machine
- **nao**: Sends output to NAO robot (requires NAO configuration)

Set via `.env` or `config.py`:
```
OUTPUT_MODE=local
```

## Security Notes

⚠️ **IMPORTANT:**
- **Never commit** `config.py` or `.env` to version control
- These files are in `.gitignore` to protect your credentials
- Always use placeholder values in `config.example.py` and `.env.example`
- Keep your API keys confidential

## File Structure

```
.
├── config.example.py      # Configuration template (safe to commit)
├── config.py              # Your actual config (DON'T commit) ⚠️
├── .env.example           # Environment variables template
├── .env                   # Your actual env vars (DON'T commit) ⚠️
├── main.py                # Main application
├── requirements.txt       # Python dependencies
├── database.json          # Knowledge database
├── audio/                 # Audio processing modules
├── nao/                   # NAO robot integration
└── nlp/                   # NLP modules
```

## Troubleshooting

### Missing configuration
If you see "Lipsește [SETTING_NAME] din config.py sau din variabilele de mediu":
- Make sure you've created `config.py` from `config.example.py`
- Or ensure environment variables are set in `.env`
- Reload your terminal/IDE after creating `.env`

### Azure API errors
- Verify your API keys are correct
- Check your Azure subscription is active
- Ensure the resource region matches your configuration
