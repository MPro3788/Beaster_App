# Beaster Decoder – Backend (FastAPI)

Ein leichtgewichtiges FastAPI-Backend für die Beaster Decoder App. 
Es stellt Endpoints zum Hochladen von Tierlauten bereit und liefert eine Dummy-ML-Analyse zurück.

## Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

## Entwicklung starten

```bash
cd backend
uvicorn main:app --reload --port 8000
```

Wichtige Endpoints:

- `GET /health` – Healthcheck
- `POST /api/v1/animal-sounds` – Audio-Upload (multipart) + optionale Tier-Hinweise
- `GET /api/v1/animal-sounds/{id}` – Analyse-Ergebnis abrufen

## Audio-Speicherung

Das Backend kann Audiodateien entweder **im Filesystem** oder in einem **S3-Bucket** ablegen.

### Filesystem (Standard)

Standardmäßig wird im lokalen Verzeichnis `data/audio` gespeichert.

Optionale Umgebungsvariablen:

- `AUDIO_STORAGE_BACKEND=filesystem`
- `AUDIO_STORAGE_DIR=pfad/zum/audio-verzeichnis` (Standard: `data/audio`)

### S3-Speicher

Um S3 zu verwenden, setze folgende Variablen:

- `AUDIO_STORAGE_BACKEND=s3`
- `AUDIO_S3_BUCKET=<name-deines-buckets>`
- `AWS_REGION=<region>` (z.B. `eu-central-1`)
- `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` (oder nutze ein anderes AWS-Credentials-Setup)
- Optional: `AUDIO_S3_PUBLIC_BASE=https://dein-cdn-oder-bucket-url` (für klickbare, öffentliche URLs)

> Hinweis: Aktuell ist die „ML“-Logik nur ein Dummy und kann später durch echte Audio-Analyse und Modelle ersetzt werden.

