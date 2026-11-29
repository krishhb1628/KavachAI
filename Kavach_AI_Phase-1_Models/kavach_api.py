"""
KAVACH-AI PHASE 1 — LOCAL SCORING API
-------------------------------------
Serves the models in this folder to the PayGuard UPI prototype.

Run:
    python kavach_api.py                (http://127.0.0.1:8765, local only)

Engines (same 60/40 formula and thresholds as step4_pipeline.py):
    text  : saved_text_model/  (DistilBERT) when real weights are present,
            otherwise TF-IDF + LogisticRegression trained once from
            scam_dataset.csv and cached as fallback_text_model.joblib.
    voice : voice_model.pkl    (RandomForest on 40 mean MFCCs, librosa).

Endpoints:
    GET  /api/health            engine + model status
    POST /api/analyze           {"transcript": "...", "audio": "High_Risk.mp3"}
    POST /api/analyze-audio     {"file": "Normal_Safe.mp3"}
"""

from __future__ import annotations

import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
TEXT_MODEL_DIR = ROOT / "saved_text_model"
VOICE_MODEL_PATH = ROOT / "voice_model.pkl"
DATASET_PATH = ROOT / "scam_dataset.csv"
FALLBACK_CACHE = ROOT / "fallback_text_model.joblib"

# step4_pipeline.py: risk = text * 60 + voice * 40  ->  0-100
WEIGHT_TEXT = 0.60
WEIGHT_VOICE = 0.40

# step4_pipeline.py thresholds
LOW_MAX = 49
MEDIUM_MAX = 75

DEMO_CLIPS = ["High_Risk.mp3", "Normal_Safe.mp3", "Urgent_Safe.mp3"]
MAX_TRANSCRIPT_CHARS = 4000


def clamp01(value: Optional[float]) -> float:
    if value is None:
        return 0.0
    return max(0.0, min(1.0, float(value)))


def verdict_for(score: int) -> Dict[str, str]:
    if score <= LOW_MAX:
        return {"level": "low", "action": "allow", "status": "LOW RISK -> Allow UPI Payment"}
    if score <= MEDIUM_MAX:
        return {"level": "medium", "action": "warn", "status": "MEDIUM RISK -> Show 15-Second Warning Timer"}
    return {"level": "high", "action": "block", "status": "HIGH RISK -> Block Payment & Require Guardian PIN"}


# ---------------------------------------------------------------- signal rules
# Explainable cues learned from the phone transcripts in step1_create_data.py.
SIGNAL_RULES = [
    ("Digital arrest threat", r"digital arrest", 0.95),
    ("OTP / UPI PIN harvesting", r"\b(otp|upi pin|pin number)\b", 0.90),
    ("'Safe custody' transfer demand", r"\b(rbi safe|safe custody|safe account|verification account|refundable)\b", 0.90),
    ("Law-enforcement impersonation",
     r"\b(cbi|cyber crime(?: cell)?|narcotics control bureau|trai|income tax department|customs (?:department|officer)|crime branch|police)\b", 0.85),
    ("Case / warrant pressure", r"\b(fir|arrest warrant|non[- ]?bailable warrant|money laundering|hawala|warrant)\b", 0.80),
    ("Secrecy demand", r"\b(do not (?:disconnect|cut|tell|inform)|stay on (?:skype|whatsapp)|under observation)\b", 0.75),
    ("Aadhaar / KYC coercion", r"\b(aadhaar|kyc (?:is )?(?:expired|pending)|account will be blocked|connection will be cut)\b", 0.70),
    ("Parcel / courier pretext", r"\b(parcel|courier|fedex|blue ?dart|illegal drugs|fake passports?)\b", 0.70),
    ("Money-transfer instruction",
     r"\b(?:transfer|pay|send)\b[^.]{0,40}\b(?:rupees|money|funds|amount|₹|\d)", 0.60),
    ("Urgency / deadline", r"\b(immediately|right now|within (?:ten|two|10|2) (?:minutes|hours)|hurry|tonight)\b", 0.50),
]
COMPILED_SIGNALS = [(label, re.compile(pattern, re.IGNORECASE), weight) for label, pattern, weight in SIGNAL_RULES]


def match_signals(transcript: str) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    seen = set()
    for label, pattern, weight in COMPILED_SIGNALS:
        if label in seen:
            continue
        hit = pattern.search(transcript)
        if hit:
            seen.add(label)
            start = max(0, hit.start() - 22)
            end = min(len(transcript), hit.end() + 22)
            excerpt = transcript[start:end].strip()
            found.append({
                "label": label,
                "phrase": hit.group(0),
                "excerpt": ("…" if start > 0 else "") + excerpt + ("…" if end < len(transcript) else ""),
                "weight": weight,
            })
    found.sort(key=lambda item: item["weight"], reverse=True)
    return found


# --------------------------------------------------------------- text engines
class TextEngine:
    """DistilBERT when the real weights are on disk, otherwise a local fallback."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._kind: Optional[str] = None
        self._note = ""
        self._tokenizer = None
        self._torch_model = None
        self._torch = None
        self._fallback = None

    # -- availability -------------------------------------------------------
    @staticmethod
    def weights_status() -> Dict[str, Any]:
        weights = TEXT_MODEL_DIR / "model.safetensors"
        if not TEXT_MODEL_DIR.exists():
            return {"present": False, "reason": "saved_text_model/ folder missing"}
        if not weights.exists():
            return {"present": False, "reason": "model.safetensors missing"}
        size = weights.stat().st_size
        if size < 1_000_000:
            return {
                "present": False,
                "bytes": size,
                "reason": "model.safetensors is a Git-LFS pointer, not trained weights",
            }
        return {"present": True, "bytes": size}

    def _try_distilbert(self) -> bool:
        status = self.weights_status()
        if not status.get("present"):
            self._note = status.get("reason", "weights unavailable")
            return False
        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
        except Exception:
            self._note = "transformers/torch not installed"
            return False
        try:
            tokenizer = AutoTokenizer.from_pretrained(str(TEXT_MODEL_DIR))
            model = AutoModelForSequenceClassification.from_pretrained(str(TEXT_MODEL_DIR))
            model.eval()
            self._tokenizer, self._torch_model, self._torch = tokenizer, model, torch
            self._kind = "distilbert"
            self._note = "fine-tuned DistilBERT from saved_text_model/"
            return True
        except Exception as exc:  # corrupt weights, version mismatch, ...
            self._note = f"DistilBERT load failed: {exc.__class__.__name__}"
            return False

    def _load_fallback(self) -> None:
        import joblib

        if FALLBACK_CACHE.exists():
            self._fallback = joblib.load(FALLBACK_CACHE)
            return

        import pandas as pd
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline

        if not DATASET_PATH.exists():
            raise RuntimeError("scam_dataset.csv not found; cannot train fallback text model")

        df = pd.read_csv(DATASET_PATH)
        pipe = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
        ])
        pipe.fit(df["text"].tolist(), df["label"].tolist())
        joblib.dump(pipe, FALLBACK_CACHE)
        self._fallback = pipe

    def ensure_loaded(self) -> None:
        if self._kind:
            return
        with self._lock:
            if self._kind:
                return
            if self._try_distilbert():
                return
            try:
                self._load_fallback()
                self._kind = "tfidf-logreg"
                self._note = (
                    "DistilBERT weights unavailable (Git-LFS pointer) - "
                    "TF-IDF + logistic regression trained on scam_dataset.csv"
                )
            except Exception as exc:
                self._kind = "keyword-only"
                self._note = f"fallback model unavailable ({exc.__class__.__name__}); using signal rules"

    # -- scoring ------------------------------------------------------------
    def scam_probability(self, transcript: str) -> Optional[float]:
        self.ensure_loaded()
        if not transcript.strip():
            return 0.0
        try:
            if self._kind == "distilbert" and self._torch_model is not None:
                inputs = self._tokenizer(
                    transcript, return_tensors="pt", truncation=True, max_length=128
                )
                with self._torch.no_grad():
                    logits = self._torch_model(**inputs).logits
                    probs = self._torch.nn.functional.softmax(logits, dim=-1)
                return clamp01(probs[0][1].item())
            if self._fallback is not None:
                return clamp01(self._fallback.predict_proba([transcript])[0][1])
        except Exception:
            return None
        return None

    def info(self) -> Dict[str, Any]:
        self.ensure_loaded()
        return {
            "engine": self._kind,
            "note": self._note,
            "dataset": f"{DATASET_PATH.name} ({_dataset_rows()} rows)" if DATASET_PATH.exists() else "missing",
        }


def _dataset_rows() -> int:
    try:
        with DATASET_PATH.open(encoding="utf-8") as handle:
            return max(0, sum(1 for _ in handle) - 1)
    except Exception:
        return 0


# -------------------------------------------------------------- voice engine
class VoiceEngine:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._clf = None
        self._librosa = None
        self._numpy = None
        self._note = ""
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        try:
            import joblib
            import librosa
            import numpy as np
        except Exception as exc:
            self._note = f"librosa/joblib unavailable: {exc.__class__.__name__}"
            return
        if not VOICE_MODEL_PATH.exists():
            self._note = "voice_model.pkl missing"
            return
        try:
            self._clf = joblib.load(VOICE_MODEL_PATH)
            self._librosa, self._numpy = librosa, np
            self._note = "RandomForest on 40 mean MFCCs (librosa)"
        except Exception as exc:
            self._note = f"voice_model.pkl load failed: {exc.__class__.__name__}"

    @property
    def available(self) -> bool:
        return self._clf is not None

    def fake_probability(self, filename: str) -> Dict[str, Any]:
        if not self.available:
            raise HTTPException(status_code=503, detail=f"Voice engine unavailable: {self._note}")
        if filename not in DEMO_CLIPS:
            raise HTTPException(status_code=400, detail=f"Unknown demo clip. Use one of {DEMO_CLIPS}")

        path = ROOT / filename
        if not path.exists():
            raise HTTPException(status_code=404, detail=f"{filename} not found")

        key = f"{filename}:{path.stat().st_mtime_ns}"
        with self._lock:
            cached = self._cache.get(key)
        if cached:
            return cached

        try:
            audio, sr = self._librosa.load(str(path), sr=22050)
            mfcc = self._numpy.mean(self._librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=40).T, axis=0)
            prob = float(self._clf.predict_proba([mfcc])[0][1])
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Audio scoring failed: {exc}") from exc

        result = {
            "file": filename,
            "duration_sec": round(len(audio) / sr, 2),
            "fake_probability": round(clamp01(prob), 4),
            "engine": "voice_model.pkl (RandomForest / 40 MFCCs)",
        }
        with self._lock:
            self._cache[key] = result
        return result

    def info(self) -> Dict[str, Any]:
        return {
            "engine": "voice_model.pkl" if self.available else "unavailable",
            "note": self._note,
            "demo_clips": DEMO_CLIPS,
        }


TEXT_ENGINE = TextEngine()
VOICE_ENGINE = VoiceEngine()


# --------------------------------------------------------------------- models
class AnalyzeRequest(BaseModel):
    transcript: str = Field(default="", max_length=MAX_TRANSCRIPT_CHARS)
    audio: Optional[str] = Field(default=None, description="Demo clip to score for voice authenticity")


class AudioRequest(BaseModel):
    file: str


app = FastAPI(title="KavachAI Phase 1 Scoring API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # loopback-only demo server
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> Dict[str, Any]:
    voice = VOICE_ENGINE.info()
    text_info = TEXT_ENGINE.info()
    return {
        "status": "ok",
        "text_engine": text_info,
        "voice_engine": voice,
        "weights": TextEngine.weights_status(),
        "weights_file": "saved_text_model/model.safetensors",
        "formula": {"text_weight": WEIGHT_TEXT, "voice_weight": WEIGHT_VOICE},
        "thresholds": {"low_max": LOW_MAX, "medium_max": MEDIUM_MAX},
    }


@app.post("/api/analyze")
def analyze(payload: AnalyzeRequest) -> Dict[str, Any]:
    transcript = (payload.transcript or "").strip()

    text_prob = TEXT_ENGINE.scam_probability(transcript)
    text_prob = clamp01(text_prob) if text_prob is not None else None

    voice_part: Optional[Dict[str, Any]] = None
    voice_prob: Optional[float] = None
    if payload.audio:
        voice_part = VOICE_ENGINE.fake_probability(payload.audio)
        voice_prob = voice_part["fake_probability"]

    # If voice audio is not supplied, reuse the text probability so the score
    # still spans 0-100 (flagged in the response instead of silently dropped).
    voice_component = voice_prob if voice_prob is not None else (text_prob or 0.0)
    text_component = text_prob if text_prob is not None else 0.0

    raw = text_component * WEIGHT_TEXT + voice_component * WEIGHT_VOICE
    score = int(round(raw * 100))
    score = max(0, min(100, score))
    verdict = verdict_for(score)

    return {
        "transcript": transcript,
        "text_scam_probability": None if text_prob is None else round(text_prob, 4),
        "voice_fake_probability": None if voice_prob is None else round(voice_prob, 4),
        "voice_source": payload.audio,
        "voice_score_reused_text": voice_prob is None,
        "risk_score": score,
        "max_score": 100,
        "level": verdict["level"],
        "action": verdict["action"],
        "status": verdict["status"],
        "signals": match_signals(transcript),
        "engines": {
            "text": TEXT_ENGINE.info(),
            "voice": VOICE_ENGINE.info(),
        },
    }


@app.post("/api/analyze-audio")
def analyze_audio(payload: AudioRequest) -> Dict[str, Any]:
    return VOICE_ENGINE.fake_probability(payload.file)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="info")
