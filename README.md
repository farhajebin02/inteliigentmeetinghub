# MeetIQ — Meeting Intelligence Hub

> AI-powered meeting transcript analysis. Upload transcripts, extract key decisions and action items, analyse speaker sentiment, and query your meetings with a natural language chatbot.

---

## 📸 Features

| Feature | Description |
|---|---|
| **📁 Multi-Transcript Upload** | Drag & drop `.txt` and `.vtt` transcript files. Validates format, detects date and speakers automatically |
| **🧠 Decision & Action Extractor** | AI reads the transcript and extracts structured decisions and action items with assignee, task, deadline, and priority |
| **💬 Contextual Chatbot** | Ask natural language questions about any meeting. Answers are grounded in the transcript with inline source citations |
| **📊 Sentiment Analysis** | Colour-coded timeline, mood score ring, and per-speaker sentiment breakdown chart |
| **🌐 Global Chat** | Query across all uploaded meetings at once |
| **⬇️ CSV Export** | Download decisions and action items as a spreadsheet |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.10+ · Flask 3.1 |
| AI / LLM | [Groq API](https://console.groq.com) · `llama-3.3-70b-versatile` |
| Frontend | Vanilla HTML · CSS (glassmorphism dark theme) · JavaScript |
| Charting | Chart.js 4.4 (CDN) |
| Storage | JSON file-based (no database required) |

---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.10 or higher
- A free [Groq API key](https://console.groq.com/keys)

### 1. Clone the repository
```bash
git clone https://github.com/your-username/meetiq.git
cd meetiq
```

### 2. Create a virtual environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
# Copy the example file
copy .env.example .env       # Windows
cp .env.example .env         # macOS / Linux
```

Open `.env` and replace the placeholder with your actual Groq API key:
```
GROQ_API_KEY=gsk_your_actual_key_here
```

Get your free key at → [console.groq.com/keys](https://console.groq.com/keys)

### 5. Run the application
```bash
python app.py
```

Open your browser at **[http://localhost:5000](http://localhost:5000)**

---

## 🚀 How to Use

### Upload a Transcript
1. Go to **Upload** in the sidebar
2. Enter a project name (e.g. "Product Team Q2")
3. Drag & drop a `.txt` or `.vtt` file — or click to browse
4. Click **Upload All Files**
5. Click **Analyse →** on the results table

### Supported Transcript Formats

**Plain Text (`.txt`)**  
Speaker name followed by a colon, then dialogue:
```
Sarah: We need to finalize the launch date by Friday.
Alex: I agree. Let's target May 22nd.
```

**WebVTT (`.vtt`)**  
Standard subtitle format with timestamps:
```
WEBVTT

00:00:05.000 --> 00:00:15.000
Sarah: We need to finalize the launch date by Friday.
```

> **Tip:** Include the meeting date in the filename (e.g. `2024-06-15_standup.txt`) for automatic date detection.

### Extract Decisions & Action Items
1. Open a meeting and click **Extract with AI**
2. The AI will identify key decisions and action items with: who is responsible, what they need to do, and by when
3. Export results as **CSV** for reporting

### Sentiment Analysis
1. Switch to the **Sentiment Analysis** tab
2. Click **Analyse Sentiment**
3. View the colour-coded timeline, overall mood score, and per-speaker breakdown
4. Click any timeline block to read that segment of the transcript

### AI Chatbot
1. Switch to the **AI Chatbot** tab
2. Type any question about the meeting:
   - *"Why was the API launch delayed?"*
   - *"What did Alex commit to by Monday?"*
   - *"What were the main concerns raised in the finance discussion?"*
3. The AI answers with inline `[Source]` citations pointing back to the transcript

### Global Chat (Cross-Meeting)
- Click **Open Global Chat** on the Dashboard
- Ask questions across all uploaded meetings at once

---

## 🏗️ Architecture

```
meetiq/
├── app.py                  # Flask application — all routes and API endpoints
├── requirements.txt        # Pinned Python dependencies
├── .env                    # Your API key (not committed to git)
├── .env.example            # Template for environment variables
├── static/
│   ├── css/style.css       # Full design system (dark glassmorphism theme)
│   └── js/utils.js         # Shared frontend utilities (toasts, chat rendering)
├── templates/
│   ├── base.html           # Layout shell with sidebar and topbar
│   ├── dashboard.html      # Home page with meeting cards and stats
│   ├── upload.html         # Transcript upload portal
│   └── meeting.html        # Meeting detail — all 4 analysis tabs
├── uploads/                # Stored transcript files (auto-created)
└── data/
    └── meetings.json       # Meeting metadata and AI results (auto-created)
```

### AI Integration Approach

All AI features use the **Groq API** with the `llama-3.3-70b-versatile` model for fast inference.

- **Extraction:** A structured prompt requests JSON output with `decisions[]` and `action_items[]` arrays. A regex-based JSON parser handles noisy LLM responses gracefully.
- **Sentiment:** The transcript is split into ~300-word segments. Each segment is scored with a label (`positive`, `negative`, `neutral`, `conflict`, `enthusiastic`, `uncertain`) and a 0–1 score. Speaker-level analysis is run in the same call.
- **Chatbot:** The transcript is injected into the system prompt with an instruction to cite sources. Multi-turn conversation history (last 6 turns) is maintained client-side and sent with each request, keeping the LLM grounded in the transcript context.

---

## 📋 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/meetings` | List all meetings |
| `GET` | `/api/meetings/<id>` | Get single meeting |
| `DELETE` | `/api/meetings/<id>` | Delete a meeting |
| `POST` | `/api/upload` | Upload transcript files |
| `POST` | `/api/meetings/<id>/extract` | Run AI extraction |
| `POST` | `/api/meetings/<id>/sentiment` | Run sentiment analysis |
| `POST` | `/api/meetings/<id>/chat` | Chat about a meeting |
| `POST` | `/api/chat` | Global cross-meeting chat |
| `GET` | `/api/meetings/<id>/export/csv` | Download extracted data as CSV |

---

## 🧪 Sample Transcripts

Two sample files are included to test all features immediately:

- `sample_meeting.vtt` — Q2 Product Planning meeting (WebVTT format, 4 speakers)
- `sample_meeting_txt.txt` — Q3 Marketing Review (plain text format, 4 speakers)

---

## 🔒 Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GROQ_API_KEY` | ✅ Yes | Your Groq API key from [console.groq.com](https://console.groq.com/keys) |

---

## 🔮 Future Enhancements

- **LiveKit Integration:** Add real-time audio/video meeting support via LiveKit, enabling live transcription and live extraction of action items/decisions directly as the meeting occurs.

---

## 📄 License

MIT License — free to use, modify, and distribute.
