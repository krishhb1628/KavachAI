# KavachAI: Privacy-First Real-Time Vishing & "Digital Arrest" Shield

**An On-Device AI & Behavioral Cybersecurity SDK Protecting Digital Payments During High-Risk Calls**

---

## Overview

Rapid digital payment adoption has triggered a surge in real-time social-engineering fraud—including **"Digital Arrest"** extortion, fake KYC alerts, and **AI voice-cloning** impersonation. Unlike traditional phishing or credential theft, vishing attackers psychologically coerce victims during active voice or video calls into voluntarily authorizing legitimate UPI or RTGS transfers.

Conventional banking fraud engines evaluate transaction metadata *after* the user enters their PIN, by which time funds have already been routed through mule accounts. **KavachAI** closes this gap with a lightweight, embeddable B2B cybersecurity SDK for UPI and mobile banking applications. It detects active coercion in real time and applies proportional, risk-tiered payment friction—without recording calls, storing transcripts, or sending audio to external servers.

![Traditional Fraud Engines vs KavachAI](visuals/privacy_and_comparison.png)

---

## Key Capabilities

* **Pre-Transaction Coercion Interception:** Detects social-engineering pressure during live calls and intervenes *before* UPI PIN authorization.
* **Zero-Knowledge Volatile RAM Processing:** Captures a rolling 10-second audio buffer strictly in device RAM and overwrites it immediately, ensuring compliance with India's Digital Personal Data Protection (DPDP) Act and mobile OS call-recording restrictions.
* **Dual-Modal Edge AI Detection:** Combines on-device Speech-to-Text + Small Language Model (SLM) coercion detection with acoustic Mel-Frequency Cepstral Coefficient (MFCC) deepfake voice analysis at `<300ms` inference latency.
* **Graduated Friction Without False Lockouts:** Fuses linguistic, acoustic, caller-metadata, and transaction signals into a `0–100` Risk Score so genuine family or medical emergencies are never permanently blocked.

---

## System Architecture

To eliminate battery drain and respect user privacy on routine calls, KavachAI operates as a context-triggered, 100% on-device Edge AI pipeline rather than an always-on background recorder.

![KavachAI System Architecture](visuals/system_architecture.png)

| Layer | Technical Implementation | Security & User Benefit |
| :--- | :--- | :--- |
| **1. Context Trigger** | Remains dormant during routine calls. Activates only when an **unsaved/VoIP call is active** AND the user **opens a UPI/banking payment screen**. | Zero idle battery overhead and complete privacy on normal calls. |
| **2. Ephemeral Audio & NLP Engine** | Captures a rolling 10-second audio buffer in volatile RAM (`AudioRecord` API). Runs INT8-quantized **Distil-Whisper** (STT) + fine-tuned **DistilBERT** to flag coercion cues (*"CBI"*, *"arrest warrant"*, *"customs parcel"*, *"digital arrest"*, *"stay on call"*). | Zero audio or text is ever written to disk or transmitted to any server. |
| **3. Acoustic Deepfake Detection** | Extracts **MFCCs** and spectral flux features (`librosa`) classified via Random Forest / lightweight edge classifier to spot vocoder artifacts. | Detects synthetic AI voice cloning of officials or relatives. |
| **4. Risk-Tiered Friction Engine** | Combines caller state, NLP coercion probability, acoustic deepfake score, and transaction amount into a unified `0–100` Risk Score. | Interrupts psychological urgency while avoiding false-positive lockouts. |

---

## Multi-Signal Risk Scoring & Graduated Intervention

A single keyword never blocks a transaction. KavachAI requires overlapping behavioral, call-state, linguistic, and acoustic indicators before escalating payment friction.

![Multi-Signal Risk Scoring and Intervention Tiers](visuals/risk_scoring_breakdown.png)

### Risk Scoring Formula (`0–100` Scale)

$$
\text{Risk Score} = S_{\text{NLP}} + S_{\text{Voice}} + S_{\text{Caller}} + S_{\text{Amount}}
$$

* **Scam & Coercion Language (`+40` pts):** High scam probability detected in live speech transcript by DistilBERT.
* **AI Voice Cloning (`+25` pts):** Synthetic vocoder artifacts flagged by the MFCC acoustic classifier.
* **Active Unknown / VoIP Caller (`+20` pts):** Ongoing call originates from an unsaved number or VoIP channel during payment initiation.
* **High / Unusual Transaction Amount (`+15` pts):** Transfer value deviates from normal user payment behavior.

### Graduated Intervention Tiers

| Risk Score | Risk Level | SDK Action & User Experience |
| :--- | :--- | :--- |
| **`0 – 49`** | **Low Risk** | **Seamless Payment:** Zero interruption; standard UPI payment flow proceeds immediately. |
| **`50 – 75`** | **Medium Risk** | **15-Second Cooling-Off Overlay:** Displays a warning (*"Active unknown call detected — police and banks never ask for money on a call"*) with a mandatory 15-second countdown timer to break scammer-induced panic. |
| **`76 – 100`** | **High Risk** | **Trusted Family Guardian Lock:** Blocks payment authorization until a pre-registered **4-digit Trusted Family Guardian PIN** is entered, enabling safe verification during genuine emergencies. |

---

## Privacy & Regulatory Alignment

* **RAM-Only Volatile Memory:** Audio buffers are overwritten every 10 seconds in transient memory; zero persistent logs, recordings, or cloud dependencies exist.
* **Embeddable B2B SDK Architecture:** Integrates directly inside trusted banking and UPI apps rather than functioning as an invasive third-party call-monitoring utility.
* **Regulatory & Fintech Readiness:** Supports RBI and NPCI guidelines on customer protection, real-time digital payment fraud mitigation, and privacy-preserving AI governance while reducing bank chargeback and fraud liabilities.

---

## Technical Stack

* **Speech-to-Text (Edge ASR):** `Distil-Whisper` (`distil-whisper/distil-small.en`, INT8 quantized)
* **Coercion NLP Classifier:** `DistilBERT` (`distilbert-base-uncased`, fine-tuned for vishing/coercion detection, INT8 quantized)
* **Acoustic Deepfake Detection:** `librosa` (40-band MFCC + spectral flux extraction) + `scikit-learn` Random Forest / edge model
* **On-Device Inference Runtimes:** `LiteRT` (TensorFlow Lite) & `ONNX Runtime` (`<300ms` latency)
* **Mobile Integration:** Android (`Kotlin`, `Jetpack Compose`, `AudioRecord` volatile RAM buffer)
