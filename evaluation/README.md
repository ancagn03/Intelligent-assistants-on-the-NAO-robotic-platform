# Evaluation Module

This folder contains all evaluation scripts and results for the thesis system.

## Scripts

### 1. `eval_retrieval.py` - Lexical Retrieval Evaluation
- **Purpose**: Evaluates the knowledge base retrieval mechanism without calling Azure services
- **Run**: `python eval_retrieval.py`
- **What it measures**:
  - Retrieval correctness (database vs fallback)
  - Score distribution across test set
  - Threshold analysis (how results vary with similarity threshold τ)
  - Normalization layer effectiveness on technical acronyms
  - Representative cases (success, fallback, failures)
- **Output**: Console output + histogram saved to `results/eval_distributie_scoruri.png`
- **Advantages**: Runs completely locally, fast, no Azure credentials needed

### 2. `eval_voice.py` - End-to-End Latency & WER Measurement
- **Purpose**: Measures actual latency and speech recognition accuracy (Word Error Rate)
- **Run**: `python eval_voice.py`
- **Requirements**:
  - Valid Azure credentials (STT + TTS)
  - Working microphone
  - Optionally: NAO robot configured for `OUTPUT_MODE=nao`
- **What it measures**:
  - Latency breakdown per pipeline stage (STT, retrieval, TTS, transfer, playback)
  - Word Error Rate (WER) for speech recognition
  - Categorized by questions (covered in DB vs outside DB)
- **Output**: Latency and WER tables printed to console

### 3. `evaluare.py` - Romanian Evaluation Script
- **Purpose**: Alternative evaluation script in Romanian for thesis documentation
- **Run**: `python evaluare.py`
- **What it measures**:
  - Source distribution (knowledge base vs generative fallback)
  - Similarity score distribution
  - Threshold analysis and optimal τ selection
  - Representative cases with detailed analysis
- **Output**: Console tables + 2 graphs saved as PNG files
  - `eval_distributie_scoruri.png`: Score distribution histogram
  - `eval_analiza_prag.png`: Accuracy vs threshold analysis

### 4. `evaluate_system.py` - English System Evaluation
- **Purpose**: Comprehensive system evaluation in English
- **Run**: `python evaluate_system.py`
- **What it measures**:
  - Normalization layer with technical acronyms
  - Retrieval mechanism accuracy
  - Latency distribution estimation
- **Output**: Detailed evaluation summary with metrics

## Results Folder

The `results/` subdirectory contains:
- `eval_rezultate.json` - Raw evaluation results (Romanian naming)
- `evaluation_results.json` - Raw evaluation results (English naming)
- `eval_distributie_scoruri.png` - Score distribution histogram
- Any other generated evaluation artifacts

## Quick Start

### Local-only evaluation (no Azure needed):
```bash
python eval_retrieval.py
```

### Full system evaluation (requires Azure + microphone):
```bash
# First configure your .env with Azure credentials
python eval_voice.py
```

### Evaluate and generate thesis figures:
```bash
python evaluare.py
```

## Notes

- **Similarity Threshold (τ)**: Currently set to 0.78 (defined in `config.py`)
- **Top-K Results**: Set to 5 (defined in `config.py`)
- **Test Set**: Located in individual evaluation scripts; edit `TEST_SET` or `IN_BASE`/`OUT_OF_BASE` to customize
- **Dependencies**: `matplotlib` is optional but recommended for graph generation
  - Install: `pip install matplotlib`

## Configuration

All evaluation scripts respect the following config parameters from `config.py`:
- `SIMILARITY_THRESHOLD`: Minimum similarity score for database match
- `TOP_K_RESULTS`: Number of top candidates to consider
- `OUTPUT_MODE`: Target deployment (`local` or `nao`)

To modify evaluation behavior, edit the constants at the top of each script.
