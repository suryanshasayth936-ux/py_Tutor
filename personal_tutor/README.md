# 🌟 Personal Socratic Tutor

A friendly, patient, and clear personal tutor built with Python and Gemini API.

## 🎯 Pedagogical Philosophy
- **Never spoils the answer:** Encourages deep student discovery.
- **Transparent Logic:** Displays a clear `### Step-by-Step Logic` / `### Thinking Process` breakdown.
- **Scaffolded Learning:** Breaks problems into bite-sized steps.
- **Socratic Guidance:** Asks one guiding question at a time.
- **Interactive Multi-Turn:** Retains the conversation history throughout the session.

---

## 🚀 How to Run

Set your `GEMINI_API_KEY` environment variable (or place it in a `.env` file in the project root):
```bash
export GEMINI_API_KEY="your_api_key_here"
```

### 1. Interactive CLI Session
```bash
python personal_tutor.py
```
*(Type your questions or problems, work through them step-by-step with the tutor, and type `exit` when done!)*

### 2. Multi-turn Demo
```bash
python demo.py
```

### 3. Programmatic Usage in Python
```python
from personal_tutor import PersonalTutorSession

session = PersonalTutorSession()

# Turn 1
response_1 = session.send_message("How do I find the area of a circle with radius 5?")
print(response_1)

# Turn 2
response_2 = session.send_message("The formula is pi * r^2, so pi * 25?")
print(response_2)
```
