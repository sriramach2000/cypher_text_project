# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A web-based cryptography toolkit featuring two cipher systems:
- **Multi-Part Caesar Cipher** (`src/caesar_decryptor.html`) - Semantic-aware text segmentation with 5-key multi-part encryption
- **RSA Cryptographic Decoder** (`src/rsa_cryptosystem_emoji_safe.html`) - RSA encryption with progressive sentence-by-sentence decryption

Both tools support full Unicode/emoji encryption via Base64-protected encoding.

## Build & Run Commands

### Local Development (Python Server)
```bash
# Install dependencies
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# Run combined server (serves HTML app + semantic analysis API)
python src/combined_server.py
# Access at http://localhost:80
```

### Docker
```bash
# Build and run
docker-compose up --build
# Access at http://localhost:8080

# Or manually
docker build -t rsa-cryptosystem .
docker run -p 8080:80 rsa-cryptosystem
```

### GCP Cloud Run Deployment
```bash
cd deploy
python deploy_gcp.py launch   # Full deployment
python deploy_gcp.py status   # Check service status
python deploy_gcp.py url      # Get public URL
python deploy_gcp.py delete   # Remove service
python deploy_gcp.py logs     # View logs
```

## Architecture

```
src/
├── caesar_decryptor.html      # Caesar cipher frontend (standalone HTML/JS)
├── rsa_cryptosystem_emoji_safe.html  # RSA cipher frontend (standalone HTML/JS)
├── semantic_analysis.py       # spaCy NLP backend for text segmentation
└── combined_server.py         # HTTP server: serves HTML + /analyze API endpoint

deploy/
├── deploy_gcp.py              # GCP Cloud Run deployment automation
└── gcp-credentials.json       # Service account credentials (not committed)
```

### Key Technical Details

**Semantic Segmentation**: The Caesar cipher uses `semantic_analysis.py` (spaCy) to split messages at logical boundaries (sentences, clauses) rather than equal character counts. Falls back to regex-based splitting if spaCy unavailable.

**Unicode/Emoji Handling**: Both ciphers use:
- `Intl.Segmenter` / `Array.from()` for proper grapheme splitting
- Base64 encoding wrapper for RSA to safely handle high Unicode code points
- Magic number markers (12345/54321) to identify Base64-encoded content

**Multi-Part Caesar**: Segments message into 5 parts, each encrypted with a different random shift key. Decryption requires knowing exact segment boundaries (stored as `window.lastEncryptedParts`).

**RSA Implementation**: Educational RSA using modular exponentiation. Generates larger primes (2000-5000) for Unicode support. Uses `modPow` for efficient exponentiation.

## API Endpoints (combined_server.py)

- `GET /` - Serves RSA cryptosystem HTML
- `GET /health` - Health check, returns `{"status": "healthy", "spacy": true/false}`
- `POST /analyze` - Semantic text analysis
  - Body: `{"text": "message"}`
  - Returns: `{"segments": [...], "entities": [...], "sentence_count": N}`
