import os
import json
import re
import uuid
from datetime import datetime
from flask import Flask, request, jsonify, render_template, send_file
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import groq

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
DATA_FILE = os.path.join(os.path.dirname(__file__), 'data', 'meetings.json')
ALLOWED_EXTENSIONS = {'txt', 'vtt'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)

# ─── Helpers ────────────────────────────────────────────────────────────────

def get_groq_client():
    api_key = os.getenv('GROQ_API_KEY', '')
    if not api_key or api_key == 'your_groq_api_key_here':
        return None
    return groq.Groq(api_key=api_key)

def load_meetings():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_meetings(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def parse_vtt(content):
    """Extract plain text and speakers from WebVTT."""
    lines = content.split('\n')
    text_lines = []
    speakers = set()
    speaker_pattern = re.compile(r'^([A-Z][^:]{1,40}):\s*(.*)')
    in_cue = False
    for line in lines:
        line = line.strip()
        if '-->' in line:
            in_cue = True
            continue
        if in_cue and line:
            m = speaker_pattern.match(line)
            if m:
                speakers.add(m.group(1).strip())
                text_lines.append(line)
            else:
                text_lines.append(line)
        elif not line:
            in_cue = False
    return '\n'.join(text_lines), list(speakers)

def parse_txt(content):
    """Extract plain text and speakers from .txt transcript."""
    speaker_pattern = re.compile(r'^([A-Z][^:]{1,40}):\s*(.*)')
    speakers = set()
    for line in content.split('\n'):
        m = speaker_pattern.match(line.strip())
        if m:
            speakers.add(m.group(1).strip())
    return content, list(speakers)

def detect_date(filename, content):
    """Try to detect meeting date from filename or content."""
    date_pattern = re.compile(r'(\d{4}[-_]\d{2}[-_]\d{2})')
    m = date_pattern.search(filename)
    if m:
        return m.group(1).replace('_', '-')
    m = date_pattern.search(content[:500])
    if m:
        return m.group(1).replace('_', '-')
    return datetime.now().strftime('%Y-%m-%d')

def word_count(text):
    return len(text.split())

def groq_chat(messages, model="llama-3.3-70b-versatile", temperature=0.3):
    client = get_groq_client()
    if not client:
        return None, "GROQ_API_KEY not configured. Please add your key to the .env file."
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=4096,
        )
        return response.choices[0].message.content, None
    except Exception as e:
        return None, str(e)

# ─── Routes ─────────────────────────────────────────────────────────────────

@app.route('/')
def dashboard():
    return render_template('dashboard.html')

@app.route('/upload')
def upload_page():
    return render_template('upload.html')

@app.route('/meeting/<meeting_id>')
def meeting_detail(meeting_id):
    return render_template('meeting.html', meeting_id=meeting_id)

# ─── API: Meetings ───────────────────────────────────────────────────────────

@app.route('/api/meetings', methods=['GET'])
def get_meetings():
    return jsonify(load_meetings())

@app.route('/api/meetings/<meeting_id>', methods=['GET'])
def get_meeting(meeting_id):
    meetings = load_meetings()
    if meeting_id not in meetings:
        return jsonify({'error': 'Meeting not found'}), 404
    return jsonify(meetings[meeting_id])

@app.route('/api/meetings/<meeting_id>', methods=['DELETE'])
def delete_meeting(meeting_id):
    meetings = load_meetings()
    if meeting_id in meetings:
        # Delete transcript file
        m = meetings[meeting_id]
        fp = os.path.join(UPLOAD_FOLDER, m.get('filename', ''))
        if os.path.exists(fp):
            os.remove(fp)
        del meetings[meeting_id]
        save_meetings(meetings)
    return jsonify({'success': True})

# ─── API: Upload ─────────────────────────────────────────────────────────────

@app.route('/api/upload', methods=['POST'])
def upload_transcript():
    if 'files' not in request.files:
        return jsonify({'error': 'No files provided'}), 400

    uploaded = []
    errors = []
    meetings = load_meetings()

    for file in request.files.getlist('files'):
        if file.filename == '':
            continue
        if not allowed_file(file.filename):
            errors.append({'filename': file.filename, 'error': 'Unsupported format. Only .txt and .vtt files are allowed.'})
            continue

        filename = secure_filename(file.filename)
        # Make unique
        base, ext = os.path.splitext(filename)
        filename = f"{base}_{uuid.uuid4().hex[:8]}{ext}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)

        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()

        if ext.lower() == '.vtt':
            text, speakers = parse_vtt(content)
        else:
            text, speakers = parse_txt(content)

        meeting_id = uuid.uuid4().hex
        detected_date = detect_date(file.filename, content)
        wc = word_count(text)
        project = request.form.get('project', 'Default Project')

        meeting = {
            'id': meeting_id,
            'original_name': file.filename,
            'filename': filename,
            'project': project,
            'date': detected_date,
            'speakers': speakers,
            'word_count': wc,
            'text': text,
            'uploaded_at': datetime.now().isoformat(),
            'decisions': [],
            'action_items': [],
            'sentiment': [],
            'chat_history': [],
            'extracted': False,
            'sentiment_done': False,
        }
        meetings[meeting_id] = meeting
        uploaded.append({'id': meeting_id, 'filename': file.filename, 'date': detected_date,
                         'speakers': speakers, 'word_count': wc, 'project': project})

    save_meetings(meetings)
    return jsonify({'uploaded': uploaded, 'errors': errors})

# ─── API: Extract ────────────────────────────────────────────────────────────

@app.route('/api/meetings/<meeting_id>/extract', methods=['POST'])
def extract(meeting_id):
    meetings = load_meetings()
    if meeting_id not in meetings:
        return jsonify({'error': 'Meeting not found'}), 404

    m = meetings[meeting_id]
    transcript = m['text'][:12000]  # limit tokens

    prompt = f"""You are an expert meeting analyst. Analyze this meeting transcript and extract:

1. KEY DECISIONS: Things the team agreed on or resolved.
2. ACTION ITEMS: Tasks assigned to specific people.

Return ONLY valid JSON in this exact format:
{{
  "decisions": [
    {{"decision": "...", "context": "...", "confidence": "high|medium|low"}}
  ],
  "action_items": [
    {{"assignee": "...", "task": "...", "deadline": "...", "priority": "high|medium|low"}}
  ]
}}

If deadline is not mentioned, write "Not specified".
If assignee is not clearly stated, write "Team".

TRANSCRIPT:
{transcript}"""

    content, error = groq_chat([{"role": "user", "content": prompt}])
    if error:
        return jsonify({'error': error}), 500

    try:
        # Extract JSON from the response
        json_match = re.search(r'\{[\s\S]*\}', content)
        if json_match:
            result = json.loads(json_match.group())
        else:
            result = {'decisions': [], 'action_items': []}
    except json.JSONDecodeError:
        result = {'decisions': [], 'action_items': []}

    meetings[meeting_id]['decisions'] = result.get('decisions', [])
    meetings[meeting_id]['action_items'] = result.get('action_items', [])
    meetings[meeting_id]['extracted'] = True
    save_meetings(meetings)

    return jsonify(result)

# ─── API: Sentiment ──────────────────────────────────────────────────────────

@app.route('/api/meetings/<meeting_id>/sentiment', methods=['POST'])
def analyze_sentiment(meeting_id):
    meetings = load_meetings()
    if meeting_id not in meetings:
        return jsonify({'error': 'Meeting not found'}), 404

    m = meetings[meeting_id]
    text = m['text']
    speakers = m.get('speakers', [])

    # Split into segments (~300 words each)
    words = text.split()
    segment_size = 300
    segments = []
    for i in range(0, len(words), segment_size):
        seg_text = ' '.join(words[i:i+segment_size])
        segments.append(seg_text)

    prompt = f"""You are a sentiment analysis expert. Analyze this meeting transcript.

Speakers identified: {', '.join(speakers) if speakers else 'Unknown'}

For each of the {len(segments)} segments below, provide sentiment analysis.
Also provide per-speaker overall sentiment.

Return ONLY valid JSON in this exact format:
{{
  "segments": [
    {{
      "index": 0,
      "label": "positive|negative|neutral|conflict|enthusiastic|uncertain",
      "score": 0.0,
      "summary": "brief summary of this segment",
      "text_preview": "first 80 chars of segment"
    }}
  ],
  "speaker_sentiment": [
    {{
      "speaker": "Name",
      "positive": 0.0,
      "negative": 0.0,
      "neutral": 0.0,
      "dominant": "positive|negative|neutral"
    }}
  ],
  "overall_score": 0.0,
  "overall_label": "positive|negative|neutral|mixed"
}}

Scores are 0.0 to 1.0. Overall score: 0=very negative, 0.5=neutral, 1=very positive.

SEGMENTS:
{chr(10).join([f"[Segment {i}]: {s[:400]}" for i, s in enumerate(segments[:15])])}

FULL TRANSCRIPT (for speaker analysis):
{text[:6000]}"""

    content, error = groq_chat([{"role": "user", "content": prompt}], temperature=0.2)
    if error:
        return jsonify({'error': error}), 500

    try:
        json_match = re.search(r'\{[\s\S]*\}', content)
        if json_match:
            result = json.loads(json_match.group())
        else:
            result = {'segments': [], 'speaker_sentiment': [], 'overall_score': 0.5, 'overall_label': 'neutral'}
    except json.JSONDecodeError:
        result = {'segments': [], 'speaker_sentiment': [], 'overall_score': 0.5, 'overall_label': 'neutral'}

    # Attach segment text previews from actual segments
    for i, seg in enumerate(result.get('segments', [])):
        if i < len(segments):
            seg['full_text'] = segments[i]

    meetings[meeting_id]['sentiment'] = result
    meetings[meeting_id]['sentiment_done'] = True
    save_meetings(meetings)

    return jsonify(result)

# ─── API: Chat ───────────────────────────────────────────────────────────────

@app.route('/api/meetings/<meeting_id>/chat', methods=['POST'])
def chat(meeting_id):
    meetings = load_meetings()
    if meeting_id not in meetings:
        return jsonify({'error': 'Meeting not found'}), 404

    data = request.get_json()
    user_message = data.get('message', '').strip()
    history = data.get('history', [])

    if not user_message:
        return jsonify({'error': 'Empty message'}), 400

    m = meetings[meeting_id]
    transcript = m['text'][:10000]

    system_prompt = f"""You are a Meeting Intelligence Assistant. You have access to the following meeting transcript from "{m['original_name']}" (held on {m['date']}).

When answering:
1. Be concise but thorough
2. Always cite the specific part of the transcript that supports your answer using the format: [Source: {m['original_name']}]
3. If the answer is not in the transcript, clearly say so
4. For action items or decisions, structure your answer clearly

MEETING TRANSCRIPT:
{transcript}"""

    messages = [{"role": "system", "content": system_prompt}]
    
    # Add history (last 6 turns)
    for turn in history[-6:]:
        messages.append({"role": turn['role'], "content": turn['content']})
    
    messages.append({"role": "user", "content": user_message})

    response, error = groq_chat(messages, temperature=0.4)
    if error:
        return jsonify({'error': error}), 500

    return jsonify({
        'response': response,
        'meeting_name': m['original_name'],
        'meeting_date': m['date']
    })

# ─── API: Cross-meeting Chat ─────────────────────────────────────────────────

@app.route('/api/chat', methods=['POST'])
def global_chat():
    meetings = load_meetings()
    data = request.get_json()
    user_message = data.get('message', '').strip()
    history = data.get('history', [])

    if not user_message:
        return jsonify({'error': 'Empty message'}), 400

    # Combine all transcripts
    combined = []
    for mid, m in meetings.items():
        combined.append(f"=== MEETING: {m['original_name']} (Date: {m['date']}) ===\n{m['text'][:3000]}")

    if not combined:
        return jsonify({'error': 'No meetings uploaded yet'}), 400

    all_transcripts = '\n\n'.join(combined[:5])  # up to 5 meetings

    system_prompt = f"""You are a Meeting Intelligence Assistant with access to multiple meeting transcripts.

When answering:
1. Search across ALL meetings provided
2. Always cite which meeting your answer comes from: [Source: Meeting Name, Date]
3. Be specific and reference actual content from the transcripts
4. If spanning multiple meetings, mention all relevant sources

AVAILABLE MEETINGS ({len(meetings)} total):
{all_transcripts}"""

    messages = [{"role": "system", "content": system_prompt}]
    for turn in history[-6:]:
        messages.append({"role": turn['role'], "content": turn['content']})
    messages.append({"role": "user", "content": user_message})

    response, error = groq_chat(messages, temperature=0.4)
    if error:
        return jsonify({'error': error}), 500

    return jsonify({'response': response, 'meetings_searched': len(meetings)})

# ─── API: Export ─────────────────────────────────────────────────────────────

@app.route('/api/meetings/<meeting_id>/export/csv', methods=['GET'])
def export_csv(meeting_id):
    meetings = load_meetings()
    if meeting_id not in meetings:
        return jsonify({'error': 'Not found'}), 404

    m = meetings[meeting_id]
    import io
    import csv

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(['TYPE', 'CONTENT', 'ASSIGNEE / CONTEXT', 'DEADLINE / CONFIDENCE', 'PRIORITY'])
    for d in m.get('decisions', []):
        writer.writerow(['Decision', d.get('decision', ''), d.get('context', ''), d.get('confidence', ''), ''])
    for a in m.get('action_items', []):
        writer.writerow(['Action Item', a.get('task', ''), a.get('assignee', ''), a.get('deadline', ''), a.get('priority', '')])

    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f"{m['original_name']}_extracted.csv"
    )

# ─── Run ─────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    app.run(debug=True, port=5000)
