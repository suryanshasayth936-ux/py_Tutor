# 🎓 Student Tutor (Gemini AI)

A lightweight, student-focused AI tutor built with Python and the Google Gemini API.

## 📌 Requirements & Constraints
1. **Single-Word / Single-Line Answers:** Formatted to deliver concise, student-curated answers with zero fluff.
2. **Strict JSON Output:** Structured via Pydantic schema validation as `{"answer": "<response>"}`.
3. **Basic / Lightweight Model:** Built on `gemini-3.5-flash-lite` (the fastest, lowest-cost Gemini 3.5 model) with automatic fallback to `gemini-3.8-flash` and exponential backoff retry logic.

---

## 🚀 Quick Start

### 1. Environment Setup
```bash
# Activate virtual environment
source .venv/bin/activate

# (Optional) Install dependencies if setting up on a new machine
pip install -r requirements.txt

# Configure your Gemini API key
cp .env.example .env
# Then add your key to .env, or export it directly:
# export GEMINI_API_KEY="your_api_key_here"
```

### 2. Web Studio (Both Modes in Browser)
Launch the web app combining both the Socratic Tutor and Quick Answer JSON mode:
```bash
python app.py
# Open http://127.0.0.1:8000
```

### 3. Interactive Tutor Mode (CLI)
Run the tutor as an interactive terminal assistant:
```bash
python tutor.py
```

### 3. Single Query Command-Line Mode
```bash
python tutor.py "2+2="
# Output: {"answer": "4"}

python tutor.py "Latest PM of India"
# Output: {"answer": "Narendra Modi"}
```

### 4. Use Programmatically in Python
```python
from tutor import StudentTutor

tutor = StudentTutor()

# Get parsed dictionary
result = tutor.ask("2+2=")
print(result)
# {'answer': '4'}

# Get raw JSON string
raw_json = tutor.ask_raw("Latest PM of India")
print(raw_json)
# {"answer": "Narendra Modi"}
```

---

## 🧪 Verification
Run the automated test suite:
```bash
python test_tutor.py
```
