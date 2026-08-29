# EchoLoop: Voice-Agent Failure Observability & Self-Healing Regression Harness
**Built for the 24-Hour VocalLabs Hackathon** | **Company Presentation: VocalLabs.ai**

---

## 🔗 Live Deployments
* **Web Application (Vercel):** [https://echoloop-vocal-labs.vercel.app/](https://echoloop-vocal-labs.vercel.app/)
* **Code Repository (GitHub):** [https://github.com/rajubhagat100/Echoloop.git](https://github.com/rajubhagat100/Echoloop.git)

---

## 1. Executive Summary & The "Why"
### The Problem: Voice AI is a Black Box in Production
As conversational voice agents (like those built by **VocalLabs.ai**) are deployed at scale, they encounter unpredictable real-world environments. A customer interaction can fail for dozens of reasons:
1. **ASR (Speech-to-Text) Failures:** Background noise, poor microphone quality, or accents causing phoneme dropouts.
2. **Context Loss / Latency Drift:** The LLM forgetting previous turns or taking too long to reply, causing conversational overlap.
3. **Reasoning & Policy Drift:** The LLM violating compliance policies or failing to execute tool calls.
4. **Interruption Handling:** The agent failing to yield when the customer speaks over it.

Traditional observability tools (e.g., Datadog, LogRocket) only capture system health (CPU, database latency). They lack the **semantic voice context** required to understand *why* a conversation went off the rails.

### The Solution: EchoLoop
**EchoLoop** is a failure-observability platform designed to turn conversational voice failures into engineering assets. Instead of just logging errors, EchoLoop captures failed calls, analyzes root causes, creates "Digital Twins" (reproducible conversational simulators), replays them under stress (adversarial conditions), and locks the resolved scenarios into **Regression Memory** so they never fail again.

---

## 2. Core Workflow: The "Self-Healing" Observability Loop
EchoLoop operates on a continuous, closed-loop workflow:

```mermaid
graph TD
    A[1. Failed Call Capture] -->|Ingest Transcript & Events| B[2. Root Cause Analysis]
    B -->|Classify Failure & Identify Segment| C[3. Digital Twin Creation]
    C -->|Generate Simulators| D[4. Adversarial Replay]
    D -->|Test under Interruption/Noise| E[5. LLM Judge Evaluation]
    E -->|Score & Validate Recovery| F[6. Regression Memory]
    F -->|Deploy to Test Suite| A
```

### 1. Failed Call Capture
EchoLoop automatically ingests calls flagged with low-confidence scores or abrupt hang-ups. It captures:
* Conversational transcripts (customer vs. agent turns).
* Network latency and voice-overlap events.
* Audio stream references.

### 2. Root Cause Analysis (RCA)
An automated LLM Judge analyzes the transcript and metadata to classify the failure into standardized categories:
* `ASR_ERROR`
* `LLM_REASONING_ERROR`
* `CONTEXT_LOSS`
* `TOOL_FAILURE`
* `POLICY_FAILURE`
* `CONVERSATION_RECOVERY_FAILURE`

It locates the exact timestamps/phonemes where the drift occurred.

### 3. Digital Twin Creation
EchoLoop generates a **Digital Twin**—a parameterized simulation scenario containing:
* The initial prompts and user intent.
* Stress conditions (e.g., background noise level, speaker interruptions).
* The expected successful path.

### 4. Adversarial Replay
Using the Digital Twin, EchoLoop triggers a simulation run against the target voice agent under controlled adversarial conditions:
* **Simulated Noise:** Injecting background noise (decibels) to stress-test the NLU model.
* **Interruption Handling:** Simulating a user talking over the agent at specific milliseconds.

### 5. Evaluation & LLM Judging
The output of the replay is sent to a multi-dimensional LLM Judge (Gemini/Groq-powered) which evaluates the agent's performance across 5 key metrics:
* **Correctness & Accuracy**
* **Context Preservation**
* **Conversational Recovery Speed**
* **Policy Compliance**
* **Quality of Interaction**

If the agent scores low or model disagreement occurs, the run is flagged for human review.

### 6. Regression Memory
Once a developer fixes the agent (e.g., by optimizing prompts, tweaking ASR noise thresholds, or updating RAG resources), the twin scenario is committed to the **Regression Test Suite**. This guarantees that future agent versions do not re-introduce the same failure.

---

## 3. Technology Stack

### Frontend (User Interface)
* **Framework:** React (v19) + TypeScript + Vite.
* **Styling:** Tailwind CSS (providing a premium dark-mode interface).
* **Data Visualization:** Recharts (rendering failure distribution charts, evaluation scores, and confidence metrics).
* **State Management:** Zustand (lightweight, reactive global store).

### Backend (API & Processing Engine)
* **Framework:** FastAPI (Python 3.12, fully async endpoints).
* **Database & ORM:** PostgreSQL + SQLAlchemy + Alembic (for database migrations).
* **Queue & Task Worker:** Redis + Python background worker (handling heavy LLM judging and replay tasks asynchronously).
* **AI & Orchestration:** LangChain + LangGraph (used to orchestrate multi-step LLM judging workflows and scenario mutations).

---

## 4. Hackathon Achievements (24-Hour Scope)
Within the 24-hour VocalLabs hackathon, we built:
1. **Fully Connected Backend API:** FastAPI server with PostgreSQL and Redis integrations.
2. **Robust Unit Tests:** Created a comprehensive test suite containing **558 test cases** (spanning database models, schema validations, LangGraph workflow pipelines, and retry mechanisms).
3. **Robust Local Testing Fallback:** Configured a seamless SQLite database fallback (`TESTING=1`) to allow tests to run on isolated host machines without requiring database setups.
4. **Dynamic Frontend Interface:** A dark-themed, data-rich React dashboard showing real-time logs, active digital twin runs, review queues, and regression charts.
5. **Vercel Deployment:** Deployed the client application live on Vercel.

---

## 5. Future Roadmap (If We Had More Time)
If given an additional 2 to 4 weeks, we would implement the following high-value features for VocalLabs.ai:

### 1. Multi-Modal Audio Distortion Simulation
* Instead of simulating noise textually, inject real audio distortion (clipping, packet loss, ambient street noise) into the audio stream before feeding it to the ASR model to test acoustic robustness.

### 2. Automatic Prompt/Code Patching (Self-Healing Prompting)
* Integrate an LLM agent that automatically suggests prompt modifications or code edits to resolve the detected root causes (e.g., "Add instruction X to the agent's system prompt to prevent policy failure Y").

### 3. Voice-Overlap Playground
* A playground interface where developers can interactively talk to the agent while hitting buttons to simulate latency lag, network jitter, or sudden interruptions, visually plotting response times.

### 4. Real-time Sentiment Drift Alarm
* Run voice sentiment analysis on incoming calls to alert human reviewers immediately when a customer is expressing high levels of frustration.
