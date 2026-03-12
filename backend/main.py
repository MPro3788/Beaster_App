from __future__ import annotations

import os
import random
import uuid
from enum import Enum
from pathlib import Path
from typing import Dict, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


class AnimalHint(str, Enum):
    auto = "auto"
    dog = "dog"
    cat = "cat"
    bird = "bird"
    other = "other"


class RawResult(BaseModel):
    animal: str
    emotion: str
    confidence: float


class AnalysisResult(BaseModel):
    id: str
    status: str
    raw_result: Optional[RawResult] = None
    text_de: Optional[str] = None
    text_en: Optional[str] = None
    audio_url: Optional[str] = None
    model_version: str = "dummy-v1"


app = FastAPI(title="Beaster Decoder API", version="0.1.0")

# Für Entwicklung: Erlaube Requests von Expo-Dev-Server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_MEMORY_STORE: Dict[str, AnalysisResult] = {}

STORAGE_BACKEND = os.getenv("AUDIO_STORAGE_BACKEND", "filesystem")  # "filesystem" oder "s3"
STORAGE_DIR = Path(os.getenv("AUDIO_STORAGE_DIR", "data/audio"))


@app.post("/api/v1/animal-sounds", response_model=AnalysisResult)
async def upload_animal_sound(
    file: UploadFile = File(...),
    hint_animal: AnimalHint = Form(AnimalHint.auto),
) -> AnalysisResult:
    if not file.content_type or not file.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="Es werden nur Audiodateien akzeptiert.")

    sound_id = f"sound_{uuid.uuid4().hex[:8]}"

    audio_url = await _persist_audio_file(file, sound_id)

    # In einem echten System würden wir die gespeicherte Datei hier analysieren:
    # Feature-Extraktion, Modell-Inferenz, etc.
    raw = _run_dummy_model(hint_animal)
    result = _build_text_result(sound_id, raw, audio_url=audio_url)

    _MEMORY_STORE[sound_id] = result
    return result


@app.get("/api/v1/animal-sounds/{sound_id}", response_model=AnalysisResult)
async def get_animal_sound(sound_id: str) -> AnalysisResult:
    result = _MEMORY_STORE.get(sound_id)
    if not result:
        raise HTTPException(status_code=404, detail="Analyse nicht gefunden.")
    return result


def _run_dummy_model(hint_animal: AnimalHint) -> RawResult:
    # Sehr vereinfachte „ML“-Logik auf Basis des Hinweises
    if hint_animal == AnimalHint.dog:
        animal = "dog"
        emotion = random.choice(["excited", "calm", "alert"])
    elif hint_animal == AnimalHint.cat:
        animal = "cat"
        emotion = random.choice(["curious", "demanding", "annoyed"])
    elif hint_animal == AnimalHint.bird:
        animal = "bird"
        emotion = random.choice(["social", "territorial", "restless"])
    elif hint_animal == AnimalHint.other:
        animal = "unknown"
        emotion = random.choice(["neutral", "active"])
    else:
        animal = random.choice(["dog", "cat", "bird", "unknown"])
        emotion = random.choice(["excited", "calm", "curious", "neutral"])

    confidence = round(0.5 + random.random() * 0.4, 2)
    return RawResult(animal=animal, emotion=emotion, confidence=confidence)


def _build_text_result(sound_id: str, raw: RawResult, audio_url: Optional[str] = None) -> AnalysisResult:
    text_de, text_en = _map_to_text(raw)
    return AnalysisResult(
        id=sound_id,
        status="done",
        raw_result=raw,
        text_de=text_de,
        text_en=text_en,
        audio_url=audio_url,
    )


def _map_to_text(raw: RawResult) -> tuple[str, str]:
    if raw.animal == "dog":
        if raw.emotion == "excited":
            return (
                "Der Hund wirkt aufgeregt und sucht aktiv deine Aufmerksamkeit – wahrscheinlich möchte er spielen oder nach draußen.",
                "The dog sounds excited and is actively seeking your attention – likely wants to play or go outside.",
            )
        if raw.emotion == "calm":
            return (
                "Der Hund klingt entspannt und ruhig, ohne Anzeichen von Stress oder Aufregung.",
                "The dog sounds relaxed and calm, with no signs of stress or excitement.",
            )
        if raw.emotion == "alert":
            return (
                "Der Hund ist aufmerksam und reagiert vermutlich auf ein Geräusch oder eine Bewegung in seiner Umgebung.",
                "The dog seems alert and is likely reacting to a sound or movement nearby.",
            )
    if raw.animal == "cat":
        if raw.emotion == "curious":
            return (
                "Die Katze klingt neugierig und erkundend – sie reagiert vermutlich auf etwas Neues in ihrer Umgebung.",
                "The cat sounds curious and exploratory – likely reacting to something new around it.",
            )
        if raw.emotion == "demanding":
            return (
                "Die Katze fordert deutlich Aufmerksamkeit oder Ressourcen wie Futter oder Nähe ein.",
                "The cat is clearly demanding attention or resources such as food or closeness.",
            )
        if raw.emotion == "annoyed":
            return (
                "Die Katze wirkt leicht genervt oder überstimuliert – sie könnte Ruhe wollen.",
                "The cat sounds slightly annoyed or overstimulated – it may want some space.",
            )
    if raw.animal == "bird":
        if raw.emotion == "social":
            return (
                "Der Vogel gibt lebhafte, soziale Rufe von sich und kommuniziert vermutlich mit seiner Umgebung oder anderen Vögeln.",
                "The bird is making lively, social calls, likely communicating with its surroundings or other birds.",
            )
        if raw.emotion == "territorial":
            return (
                "Der Vogel klingt territorial und versucht möglicherweise, seinen Bereich zu markieren oder Eindringlinge zu warnen.",
                "The bird sounds territorial and may be marking its area or warning off intruders.",
            )
        if raw.emotion == "restless":
            return (
                "Der Vogel wirkt unruhig oder angespannt – möglicherweise reagiert er auf Stress oder Reize.",
                "The bird sounds restless or tense – possibly reacting to stress or stimuli.",
            )

    if raw.emotion in {"neutral", "active"}:
        return (
            "Der Laut deutet auf Aktivität hin, ohne klare Anzeichen starker Freude oder starken Stresses.",
            "The sound suggests activity without clear signs of strong joy or strong stress.",
        )

    return (
        "Der Laut lässt sich nicht eindeutig zuordnen, deutet aber auf ein moderates Erregungsniveau hin.",
        "The sound cannot be clearly assigned but suggests a moderate level of arousal.",
    )


async def _persist_audio_file(file: UploadFile, sound_id: str) -> Optional[str]:
    """
    Speichert die Audiodatei je nach Backend entweder im Filesystem oder in einem S3-Bucket.
    Gibt eine URL oder einen Pfad zurück, der in der Analyse referenziert werden kann.
    """
    content_type = file.content_type or ""

    if STORAGE_BACKEND == "filesystem":
        STORAGE_DIR.mkdir(parents=True, exist_ok=True)

        if "/" in file.filename:
            filename = file.filename.rsplit("/", 1)[-1]
        else:
            filename = file.filename or "recording"

        ext = ""
        if "." in filename:
            ext = "." + filename.rsplit(".", 1)[-1]
        elif content_type.startswith("audio/"):
            ext = "." + content_type.split("/", 1)[-1]

        target_path = STORAGE_DIR / f"{sound_id}{ext}"
        data = await file.read()
        target_path.write_bytes(data)

        return str(target_path.resolve())

    if STORAGE_BACKEND == "s3":
        try:
            import boto3  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "AUDIO_STORAGE_BACKEND='s3' gesetzt, aber boto3 ist nicht installiert."
            ) from exc

        bucket = os.getenv("AUDIO_S3_BUCKET")
        if not bucket:
            raise RuntimeError("Für S3-Storage muss AUDIO_S3_BUCKET gesetzt sein.")

        if "/" in file.filename:
            filename = file.filename.rsplit("/", 1)[-1]
        else:
            filename = file.filename or "recording"

        ext = ""
        if "." in filename:
            ext = "." + filename.rsplit(".", 1)[-1]
        elif content_type.startswith("audio/"):
            ext = "." + content_type.split("/", 1)[-1]

        key = f"animal-sounds/{sound_id}{ext}"

        s3 = boto3.client(
            "s3",
            region_name=os.getenv("AWS_REGION"),
        )

        file.file.seek(0)
        s3.upload_fileobj(
            file.file,
            bucket,
            key,
            ExtraArgs={"ContentType": content_type or "application/octet-stream"},
        )

        public_base = os.getenv("AUDIO_S3_PUBLIC_BASE")
        if public_base:
            return f"{public_base.rstrip('/')}/{key}"

        return f"s3://{bucket}/{key}"

    # Unbekannter Storage-Backend-Typ – nichts speichern
    return None


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "version": app.version}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

