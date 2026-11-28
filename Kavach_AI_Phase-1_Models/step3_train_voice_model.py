"""
STEP 3: Train the Deepfake Voice Detector (librosa + Random Forest)
-------------------------------------------------------------------
What this script does:
1. Looks inside two folders that you create:
   - 'audio_data/real/' -> Put real human voice .wav or .mp3 files here
   - 'audio_data/fake/' -> Put AI-cloned voice .wav or .mp3 files here
2. Uses 'librosa' to convert each audio file into 40 MFCC numbers (sound fingerprint).
3. Trains a Random Forest classifier (just like Kaggle!) to tell Real (0) vs Fake (1) apart.
4. Saves the trained model as 'voice_model.pkl' so Step 4 can load it instantly.
"""

import os
import glob
import librosa
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

def extract_mfcc(file_path):
    """
    Takes an audio file path, loads the sound wave, and returns 40 average MFCC numbers.
    """
    # Load audio (resamples to standard 22050 Hz automatically)
    audio, sample_rate = librosa.load(file_path, sr=22050)
    
    # Extract 40 MFCC features across time, then take the mean (average) to get 40 numbers
    mfccs = librosa.feature.mfcc(y=audio, sr=sample_rate, n_mfcc=40)
    mfccs_scaled = np.mean(mfccs.T, axis=0)
    return mfccs_scaled

def main():
    real_folder = "audio_data/real"
    fake_folder = "audio_data/fake"

    # Make sure folders exist so the user knows where to put files
    os.makedirs(real_folder, exist_ok=True)
    os.makedirs(fake_folder, exist_ok=True)

    # Find all .wav and .mp3 files in both folders
    real_files = glob.glob(os.path.join(real_folder, "*.wav")) + glob.glob(os.path.join(real_folder, "*.mp3"))
    fake_files = glob.glob(os.path.join(fake_folder, "*.wav")) + glob.glob(os.path.join(fake_folder, "*.mp3"))

    if len(real_files) == 0 or len(fake_files) == 0:
        print("ERROR: No audio files found!")
        print(f"Please put real voice clips in '{real_folder}/' and AI fake clips in '{fake_folder}/', then run again.")
        return

    X = []  # Will hold lists of 40 numbers (features)
    y = []  # Will hold labels: 0 for Real, 1 for AI Fake

    print(f"Processing {len(real_files)} REAL voice files...")
    for file in real_files:
        try:
            features = extract_mfcc(file)
            X.append(features)
            y.append(0)  # 0 = Real Human
        except Exception as e:
            print(f"Skipped {file}: {e}")

    print(f"Processing {len(fake_files)} FAKE AI voice files...")
    for file in fake_files:
        try:
            features = extract_mfcc(file)
            X.append(features)
            y.append(1)  # 1 = AI Deepfake
        except Exception as e:
            print(f"Skipped {file}: {e}")

    # Convert lists to numpy arrays for scikit-learn
    X = np.array(X)
    y = np.array(y)

    # Split into 80% training data and 20% testing data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Train the Random Forest Classifier (100 decision trees)
    print("Training Random Forest model...")
    clf = RandomForestClassifier(n_estimators=100, random_state=42)
    clf.fit(X_train, y_train)

    # Check accuracy on test data
    predictions = clf.predict(X_test)
    acc = accuracy_score(y_test, predictions)
    print(f"Model Accuracy on Test Audio: {acc * 100:.2f}%")

    # Save the trained Random Forest model to a file
    joblib.dump(clf, "voice_model.pkl")
    print("Success! Saved voice detector model to 'voice_model.pkl'.")

if __name__ == "__main__":
    main()
