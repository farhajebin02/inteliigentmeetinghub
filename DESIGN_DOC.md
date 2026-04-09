# Design Document: Meeting Intelligence Hub

## 1. System Architecture & Tech Stack

**Frontend:** Vanilla JS, HTML, CSS (Custom Glassmorphism)
**Backend:** Python 3.10+ with Flask 3.1
**AI/LLM:** Groq API (`llama-3.3-70b-versatile`)
**Storage:** File-based JSON (`data/meetings.json`)
**Charts & Visualization:** Chart.js

**Rationale:**
- **Flask:** Lightweight, highly modular, and easily runs locally without heavy dependencies. Perfect for rapid API development and easy evaluation.
- **Groq & Llama 3.3 70B:** Chosen for its extraordinarily fast inference speed and strong reasoning capabilities. It handles long, unstructured meeting context efficiently.
- **Vanilla Frontend:** Avoided heavy compilation frameworks (like React/Next.js) to minimize setup complexity for the reviewer, while still delivering a highly interactive, premium UI/UX via custom CSS, far exceeding standard Gradio/Streamlit defaults.

---

## 2. Trade-offs & Implementation Decisions

### Full-Context Prompting vs. Chunked RAG
* **Decision:** The chatbot currently injects the transcript directly into the prompt context rather than using a traditional chunk-and-embed Vector DB (like FAISS or ChromaDB).
* **Trade-off:** Traditional RAG is useful for massive document knowledge bases, but for individual meetings or small batches of meetings, modern LLMs have massive context windows that can absorb the entire transcript. Full-context injection ensures the LLM has the complete picture and doesn't lose meaning across poorly-drawn chunk boundaries. Adding a Vector DB would add unnecessary setup state (Docker, local DBs) for the evaluator.

### File-Based JSON Storage vs. Database
* **Decision:** Used a local `meetings.json` file for persistence instead of SQLite or PostgreSQL.
* **Trade-off:** A relational database scales better, but JSON storage ensures a completely frictionless "zero-setup" experience for you to run the code immediately. The application is single-user for evaluation purposes, making concurrency issues moot.

---

## 3. Problem-Solving, Edge Cases & Robustness

### 1. Noisy / Malformed Transcripts
- **Handling:** The application uses custom parsing logic for both `.vtt` (WebVTT) and `.txt` files. For `.vtt`, it automatically detects structured cues, strips away irrelevant timestamp metadata, and cleanly extracts the core `Speaker: Dialogue` format.

### 2. Guarding Against LLM Parsing Failures
- **Handling:** LLMs often wrap JSON outputs in markdown or conversational filler (e.g., "Here is the JSON..."). The backend uses a proactive Regular Expression (`re.search(r'\{[\s\S]*\}', content)`) to safely extract the structured JSON payload, preventing the frontend from crashing on `JSON.parse`. Fallback empty arrays are used if parsing completely fails.

### 3. Hallucination Mitigation
- **Handling:** The Chatbot's system prompt strictly grounds the LLM: *"If the answer is not in the transcript, clearly say so."* It forces the AI to output inline citations `[Source: filename]` so users can verify the origin of statements, drastically reducing completely fabricated answers.

### 4. Application Stability
- **Handling:** If the Groq API becomes unavailable or an API key is missing/invalid, the Flask backend catches the exception and returns a graceful JSON error message, which the frontend displays as a non-blocking toast notification. Transcripts are purposefully capped to safe token limits to prevent API timeouts during testing.
