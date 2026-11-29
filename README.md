<div align="center">
  <h1>🛡️ KavachAI</h1>
  <p><strong>Privacy-First Real-Time Vishing &amp; "Digital Arrest" Shield</strong></p>
  <p><em>An On-Device AI &amp; Behavioral Cybersecurity SDK Protecting Digital Payments During High-Risk Calls</em></p>
  <p>
    <span><code>⚡ &lt;300ms Edge Latency</code></span> &nbsp;•&nbsp;
    <span><code>🔒 100% Volatile RAM</code></span> &nbsp;•&nbsp;
    <span><code>⚖️ DPDP Act Compliant</code></span> &nbsp;•&nbsp;
    <span><code>📱 Android B2B SDK</code></span>
  </p>
</div>

---

## <span>🔍 Overview</span>

Rapid digital payment adoption has triggered a surge in real-time social-engineering fraud—including **"Digital Arrest"** extortion, fake KYC alerts, and **AI voice-cloning** impersonation. Unlike traditional phishing or credential theft, vishing attackers psychologically coerce victims during active voice or video calls into voluntarily authorizing legitimate UPI or RTGS transfers.

Conventional banking fraud engines evaluate transaction metadata *after* the user enters their PIN, by which time funds have already been routed through mule accounts. **KavachAI** closes this gap with a lightweight, embeddable B2B cybersecurity SDK for UPI and mobile banking applications. It detects active coercion in real time and applies proportional, risk-tiered payment friction—without recording calls, storing transcripts, or sending audio to external servers.

<div align="center">
  <img src="visuals/privacy_and_comparison.png" alt="Traditional Fraud Engines vs KavachAI" width="100%" />
</div>

---

## <span>✨ Key Capabilities &amp; Regulatory Alignment</span>

* <span>🛑</span> **Pre-Transaction Coercion Interception:** Detects social-engineering pressure during live calls and intervenes *before* UPI PIN authorization.
* <span>🧠</span> **Zero-Knowledge Volatile RAM Processing:** Captures a rolling 10-second audio buffer strictly in transient device RAM (`AudioRecord` API) and overwrites it immediately. Zero persistent logs, recordings, or cloud uploads exist, ensuring compliance with India's Digital Personal Data Protection (DPDP) Act and mobile OS restrictions.
* <span>🎙️</span> **Dual-Modal Edge AI Detection:** Combines on-device Speech-to-Text + Small Language Model (SLM) coercion detection with acoustic Mel-Frequency Cepstral Coefficient (MFCC) deepfake voice analysis at `<300ms` inference latency.
* <span>⚖️</span> **Graduated Friction Without False Lockouts:** Fuses linguistic, acoustic, caller-metadata, and transaction signals into a `0–100` Risk Score so genuine family or medical emergencies are never permanently blocked.
* <span>🏦</span> **Embeddable B2B Fintech Architecture:** Integrates directly inside trusted banking and UPI apps rather than acting as an invasive third-party call monitor, aligning with RBI and NPCI fraud mitigation guidelines while reducing chargeback liabilities.

---

## <span>🏗️ System Architecture</span>

To eliminate battery drain and respect user privacy on routine calls, KavachAI operates as a context-triggered, 100% on-device Edge AI pipeline rather than an always-on background recorder.

<div align="center">
  <img src="visuals/system_architecture.png" alt="KavachAI System Architecture" width="100%" />
</div>

| Layer | Technical Implementation | Security &amp; User Benefit |
| :--- | :--- | :--- |
| <span>⚡</span> **1. Context Trigger** | Remains dormant during routine calls. Activates only when an **unsaved/VoIP call is active** AND the user **opens a UPI/banking payment screen**. | Zero idle battery overhead and complete privacy on normal calls. |
| <span>🗣️</span> **2. Ephemeral Audio &amp; NLP Engine** | Captures a rolling 10-second audio buffer in volatile RAM. Runs INT8-quantized **Distil-Whisper** (STT) + fine-tuned **DistilBERT** to flag coercion cues (*"CBI"*, *"arrest warrant"*, *"customs parcel"*, *"digital arrest"*, *"stay on call"*). | Zero audio or text is ever written to disk or transmitted to any server. |
| <span>🔊</span> **3. Acoustic Deepfake Detection** | Extracts **MFCCs** and spectral flux features (`librosa`) classified via Random Forest / lightweight edge classifier to spot vocoder artifacts. | Detects synthetic AI voice cloning of officials or relatives. |
| <span>🛡️</span> **4. Risk-Tiered Friction Engine** | Combines caller state, NLP coercion probability, acoustic deepfake score, and transaction amount into a unified `0–100` Risk Score. | Interrupts psychological urgency while avoiding false-positive lockouts. |

---

## <span>📊 Multi-Signal Risk Scoring &amp; Graduated Intervention</span>

A single keyword never blocks a transaction. KavachAI requires overlapping behavioral, call-state, linguistic, and acoustic indicators before escalating payment friction.

<div align="center">
  <img src="visuals/risk_scoring_breakdown.png" alt="Multi-Signal Risk Scoring and Intervention Tiers" width="100%" />
</div>

### <span>🧮 Risk Scoring Formula (`0–100` Scale)</span>

$$
\text{Risk Score} = S_{\text{NLP}} + S_{\text{Voice}} + S_{\text{Caller}} + S_{\text{Amount}}
$$

* <span>💬</span> **Scam &amp; Coercion Language (`+40` pts):** High scam probability detected in live speech transcript by DistilBERT.
* <span>🤖</span> **AI Voice Cloning (`+25` pts):** Synthetic vocoder artifacts flagged by the MFCC acoustic classifier.
* <span>📞</span> **Active Unknown / VoIP Caller (`+20` pts):** Ongoing call originates from an unsaved number or VoIP channel during payment initiation.
* <span>💸</span> **High / Unusual Transaction Amount (`+15` pts):** Transfer value deviates from normal user payment behavior.

### <span>🚦 Graduated Intervention Tiers</span>

| Risk Score | Risk Level | SDK Action &amp; User Experience |
| :--- | :--- | :--- |
| **`0 – 49`** | <span>🟢</span> **Low Risk** | **Seamless Payment:** Zero interruption; standard UPI payment flow proceeds immediately. |
| **`50 – 75`** | <span>🟡</span> **Medium Risk** | **15-Second Cooling-Off Overlay:** Displays a warning (*"Active unknown call detected — police and banks never ask for money on a call"*) with a mandatory 15-second countdown timer to break scammer-induced panic. |
| **`76 – 100`** | <span>🔴</span> **High Risk** | **Trusted Family Guardian Lock:** Blocks payment authorization until a pre-registered **4-digit Trusted Family Guardian PIN** is entered, enabling safe verification during genuine emergencies. |

---

## <span>⚙️ Technical Stack</span>

* <span>🎙️</span> **Speech-to-Text (Edge ASR):** `Distil-Whisper` (`distil-whisper/distil-small.en`, INT8 quantized)
* <span>🧠</span> **Coercion NLP Classifier:** `DistilBERT` (`distilbert-base-uncased`, fine-tuned for vishing/coercion detection, INT8 quantized)
* <span>📈</span> **Acoustic Deepfake Detection:** `librosa` (40-band MFCC + spectral flux extraction) + `scikit-learn` Random Forest / edge model
* <span>⚡</span> **On-Device Inference Runtimes:** `LiteRT` (TensorFlow Lite) &amp; `ONNX Runtime` (`<300ms` latency)
* <span>📱</span> **Mobile Integration:** Android (`Kotlin`, `Jetpack Compose`, `AudioRecord` volatile RAM buffer)

---

## <span>🚀 Run Locally</span>

### <span>📋 Prerequisites</span>

* **Android Studio** (latest stable release)
* An Android emulator or physical Android device

### <span>🛠️ Setup &amp; Build Steps</span>

1. <span>📂</span> **Open the Project:** Launch Android Studio, select **Open**, and choose the root directory of this repository.
2. <span>🔄</span> **Sync Dependencies:** Allow Android Studio to sync Gradle files and resolve any SDK/dependency incompatibilities automatically.
3. <span>🔑</span> **Configure Environment Variables:** Create a `.env` file in the project root directory and add your Gemini API key (refer to `.env.example` for formatting):
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```
4. <span>🧹</span> **Clean Debug Signing Config:** Open the app's `build.gradle.kts` file and remove the following line if present:
   ```kotlin
   signingConfig = signingConfigs.getByName("debugConfig")
   ```
5. <span>▶️</span> **Run the Application:** Select your target emulator or physical device in Android Studio and click **Run** (`Shift + F10`).
