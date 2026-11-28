"""
STEP 4: Complete KavachAI Phase 1 Pipeline
------------------------------------------
How to run this from your terminal:
    python step4_pipeline.py my_test_call.wav

What this script does:
1. Takes the audio filename you typed in the command line.
2. Uses Distil-Whisper (Speech-to-Text) to transcribe what was spoken in the audio.
3. Passes that text to your trained DistilBERT model (from Step 2) to get a Scam Text Score.
4. Passes the audio to librosa + Random Forest (from Step 3) to get an AI Voice Score.
5. Combines them into a final 0-100 Risk Score and decides whether to Allow, Warn, or Block!
"""

import sys
import os
import librosa
import numpy as np
import joblib
import torch
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification

def get_text_scam_probability(transcript):
    model_path = "./saved_text_model"
    if not os.path.exists(model_path):
        raise FileNotFoundError("Folder './saved_text_model' not found! Run step2_train_text_model.py first.")

    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = AutoModelForSequenceClassification.from_pretrained(model_path)

    inputs = tokenizer(transcript, return_tensors="pt", truncation=True, max_length=128)
    with torch.no_grad():
        outputs = model(**inputs)
        probabilities = torch.nn.functional.softmax(outputs.logits, dim=-1)

    return probabilities[0][1].item()

def get_voice_fake_probability(audio_path):
    model_file = "voice_model.pkl"
    if not os.path.exists(model_file):
        raise FileNotFoundError("File 'voice_model.pkl' not found! Run step3_train_voice_model.py first.")

    clf = joblib.load(model_file)
    audio, sample_rate = librosa.load(audio_path, sr=22050)
    mfccs = np.mean(librosa.feature.mfcc(y=audio, sr=sample_rate, n_mfcc=40).T, axis=0)
    return clf.predict_proba([mfccs])[0][1]

def main():
    if len(sys.argv) != 2:
        print("Usage: python step4_pipeline.py <audio_filename>")
        sys.exit(1)

    audio_file = sys.argv[1]
    if not os.path.exists(audio_file):
        print(f"Error: Audio file '{audio_file}' not found in the current folder.")
        sys.exit(1)

    print(f"\n--- Analyzing Call Audio: {audio_file} ---")

    print("[1/3] Transcribing audio to text using Distil-Whisper...")
    whisper_pipe = pipeline("automatic-speech-recognition", model="distil-whisper/distil-small.en")
    transcript = whisper_pipe(audio_file)["text"].strip()
    print(f'      Transcript: "{transcript}"')

    print("[2/3] Checking text for scam patterns...")
    text_scam_prob = get_text_scam_probability(transcript)
    print(f"      Scam Text Confidence: {text_scam_prob * 100:.1f}%")

    print("[3/3] Checking voice acoustics for AI cloning...")
    voice_fake_prob = get_voice_fake_probability(audio_file)
    print(f"      AI Deepfake Voice Confidence: {voice_fake_prob * 100:.1f}%")

    risk_score = round((text_scam_prob * 60) + (voice_fake_prob * 40))

    print("\n==========================================")
    print(f"FINAL KAVACH-AI RISK SCORE: {risk_score} / 100")
    if risk_score <= 49:
        print("STATUS: LOW RISK -> Allow UPI Payment")
    elif risk_score <= 75:
        print("STATUS: MEDIUM RISK -> Show 15-Second Warning Timer")
    else:
        print("STATUS: HIGH RISK -> Block Payment & Require Guardian PIN!")
    print("==========================================\n")

if __name__ == "__main__":
    main()