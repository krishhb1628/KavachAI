"""
MAIN ORCHESTRATOR: Run the Entire KavachAI Phase 1 Pipeline with One Command
-----------------------------------------------------------------------------
How to run:
    python main.py your_audio_file.wav

What this script does automatically:
1. Checks if you passed a valid audio filename in the command line.
2. Step 1 Check: If 'scam_dataset.csv' does not exist yet, runs 'step1_create_data.py'.
3. Step 2 Check: If 'saved_text_model/' does not exist yet, runs 'step2_train_text_model.py'.
4. Step 3 Check: If 'voice_model.pkl' does not exist yet, runs 'step3_train_voice_model.py'.
5. Step 4 Run: Runs 'step4_pipeline.py' on your test audio file to calculate the 0-100 Risk Score.

Smart Feature:
Steps 1, 2, and 3 only run ONCE (the first time). On your second or third test,
'main.py' sees that the models are already trained and jumps straight to Step 4 in seconds!
"""

import os
import sys
import subprocess


def run_script(script_name, extra_args=None):
    """
    Helper function to run another Python file in the same environment.
    Uses 'sys.executable' so GitHub Codespaces uses the exact same Python setup.
    """
    if not os.path.exists(script_name):
        print(f"[ERROR] Required file '{script_name}' is missing from this folder!")
        sys.exit(1)

    command = [sys.executable, script_name]
    if extra_args:
        command.extend(extra_args)

    print(f"\n>>> Running: {' '.join(command)}")
    # subprocess.run executes the script and waits for it to finish
    result = subprocess.run(command)

    # If the script crashed (non-zero exit code), stop the pipeline immediately
    if result.returncode != 0:
        print(f"\n[ERROR] '{script_name}' failed with exit code {result.returncode}. Stopping.")
        sys.exit(result.returncode)


def main():
    # ---------------------------------------------------------
    # 0. Validate Command-Line Input (argc / argv check)
    # ---------------------------------------------------------
    if len(sys.argv) != 2:
        print("Usage:   python main.py <audio_filename>")
        print("Example: python main.py test_scam.wav")
        sys.exit(1)

    test_audio_file = sys.argv[1]

    # Check right away if your test audio file exists before doing any training
    if not os.path.exists(test_audio_file):
        print(f"[ERROR] Test audio file '{test_audio_file}' was not found in this folder.")
        print("Please place your .wav or .mp3 test file in the same folder as main.py and try again.")
        sys.exit(1)

    print("==========================================================")
    print("         KAVACH-AI PHASE 1: MASTER PIPELINE               ")
    print("==========================================================")

    # ---------------------------------------------------------
    # 1. STEP 1: Dataset Generation
    # ---------------------------------------------------------
    if not os.path.exists("scam_dataset.csv"):
        print("\n[STEP 1/4] 'scam_dataset.csv' not found. Generating dataset...")
        run_script("step1_create_data.py")
    else:
        print("\n[STEP 1/4] OK - 'scam_dataset.csv' already exists. Skipping.")

    # ---------------------------------------------------------
    # 2. STEP 2: Scam Text Classifier Training (DistilBERT)
    # ---------------------------------------------------------
    # Check if folder exists AND is not empty
    text_model_ready = os.path.isdir("saved_text_model") and len(os.listdir("saved_text_model")) > 0
    if not text_model_ready:
        print("\n[STEP 2/4] 'saved_text_model/' not found. Training DistilBERT (this may take a few minutes)...")
        run_script("step2_train_text_model.py")
    else:
        print("\n[STEP 2/4] OK - 'saved_text_model/' already trained. Skipping.")

    # ---------------------------------------------------------
    # 3. STEP 3: Deepfake Voice Detector Training (Random Forest)
    # ---------------------------------------------------------
    if not os.path.exists("voice_model.pkl"):
        print("\n[STEP 3/4] 'voice_model.pkl' not found. Training voice detector...")
        run_script("step3_train_voice_model.py")

        # Double-check if voice_model.pkl was actually created
        # (step3 exits early without crashing if audio_data/real or fake is empty)
        if not os.path.exists("voice_model.pkl"):
            print("\n[ACTION REQUIRED] Training stopped because 'voice_model.pkl' was not created.")
            print("Make sure you have placed training clips inside BOTH folders:")
            print("  1. audio_data/real/  (real human voice .wav or .mp3 files)")
            print("  2. audio_data/fake/  (AI-cloned voice .wav or .mp3 files)")
            print(f"Once added, run: python main.py {test_audio_file}")
            sys.exit(1)
    else:
        print("\n[STEP 3/4] OK - 'voice_model.pkl' already trained. Skipping.")

    # ---------------------------------------------------------
    # 4. STEP 4: End-to-End Risk Score Prediction
    # ---------------------------------------------------------
    print(f"\n[STEP 4/4] All models ready! Analyzing '{test_audio_file}'...")
    run_script("step4_pipeline.py", extra_args=[test_audio_file])


if __name__ == "__main__":
    main()
