# JARVIS — Setup Guide (Windows)

## Prerequisites

- Python 3.11+ (https://www.python.org/downloads/)
- An Anthropic API key (https://console.anthropic.com)
- A microphone (optional — text mode works without one)

---

## Step 1 — Install Dependencies

Some packages need prerequisites on Windows:

### PyAudio (for microphone input)
PyAudio requires PortAudio. Easiest method:
```
pip install pipwin
pipwin install pyaudio
```
If that fails, download the wheel directly:
→ https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
→ `pip install PyAudio‑0.2.14‑cpXX‑cpXX‑win_amd64.whl`

### All other dependencies
```
pip install -r requirements.txt
```

---

## Step 2 — Configure API Key

```
copy .env.example .env
```

Open `.env` in any text editor and set:
```
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
```

---

## Step 3 — Run JARVIS

```bash
# Voice mode (requires microphone)
python main.py

# Text mode (no microphone needed — best for testing)
python main.py --text

# Single task and exit
python main.py --once "What is the weather in Chennai today?"

# No voice output (display only)
python main.py --text --no-voice-out
```

---

## Step 4 — Verify It Works

Test these tasks in order:

1. `"What time is it?"` — tests basic Claude response
2. `"Search for today's news headlines"` — tests web search
3. `"What files are in my Downloads folder?"` — tests file tools
4. `"What's my CPU usage?"` — tests system tools
5. `"Open Notepad"` — tests computer control
6. `"Take a screenshot and save it"` — tests screenshot

---

## Upgrading Voice Quality (Optional)

The default voice (pyttsx3) is functional but robotic.
For a much better JARVIS voice, use ElevenLabs:

1. Sign up at https://elevenlabs.io (free tier available)
2. Choose a voice, copy its Voice ID
3. In `.env`:
   ```
   ELEVENLABS_API_KEY=your-key
   ELEVENLABS_VOICE_ID=your-voice-id
   ```
4. `pip install elevenlabs`

Recommended voice: "Adam" or "Daniel" (British English) for the JARVIS feel.

---

## Adding a New Tool

1. Create `tools/my_tool.py` with:
   - A schema dict (Anthropic tool format)
   - An implementation function
   - A `register(registry)` function

2. In `jarvis/__init__.py`, add:
   ```python
   from tools import my_tool
   my_tool.register(registry)
   ```

That's it. JARVIS will automatically offer the new tool to Claude on the next run.

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `No module named 'pyaudio'` | Use `--text` flag, or install via pipwin |
| Microphone not detected | Check Windows sound settings → Input devices |
| `ANTHROPIC_API_KEY not set` | Check your `.env` file is in the `jarvis/` folder |
| `rich` not found | `pip install rich` |
| PyAutoGUI fails | Run terminal as Administrator |
| Voice output stutters | Lower `JARVIS_VOICE_RATE` in `.env` (try 150) |

---

## Project Structure

```
jarvis/
├── main.py                  ← Entry point — run this
├── .env                     ← Your config (never commit this)
├── requirements.txt
│
├── config/__init__.py       ← Centralised settings
│
├── core/
│   ├── llm.py               ← Claude API abstraction
│   ├── registry.py          ← Tool registry
│   └── agent.py             ← Agent loop (plan → execute → repeat)
│
├── voice/
│   ├── listener.py          ← Microphone → text (STT)
│   └── speaker.py           ← Text → speech (TTS)
│
├── tools/
│   ├── web_tools.py         ← search_web, fetch_page
│   ├── computer_tools.py    ← open apps, screenshot, clipboard, system info
│   ├── file_tools.py        ← read/write/find/move files
│   └── code_tools.py        ← run Python, PowerShell, git, pip
│
├── memory/
│   ├── session.py           ← In-session tool call log
│   └── longterm.py          ← SQLite cross-session memory
│
├── interface/
│   └── display.py           ← Rich terminal output
│
├── outputs/                 ← Screenshots, generated files
├── logs/                    ← (future logging)
└── memory/                  ← SQLite database file lives here
```

---

## What JARVIS Can Do (v1)

| Capability | Example Command |
|---|---|
| Web search | "Find the latest Python 3.13 features" |
| Fetch a page | "Read the Wikipedia article on quantum computing" |
| Open apps | "Open VS Code" / "Open Spotify" |
| Close apps | "Close Chrome" |
| Screenshot | "Take a screenshot" |
| Clipboard | "What's in my clipboard?" / "Copy this to my clipboard: ..." |
| System info | "How much RAM am I using?" |
| Browse web | "Open youtube.com in my browser" |
| Read files | "Read my resume at C:\\Users\\me\\resume.txt" |
| Write files | "Save today's date and these notes to notes.txt" |
| Find files | "Find all .pdf files in my Documents folder" |
| Run Python | "Calculate the compound interest on $10,000 at 7% for 10 years" |
| Run shell | "List the last 5 commands in my PowerShell history" |
| Git | "What's the git status of D:\\Projects\\myapp?" |
| Install packages | "Install the pandas library" |
| Analyse code | "Analyse the Python file at D:\\Projects\\app\\main.py" |

---

## Roadmap (Build These Next)

1. **Wake word** ("Hey JARVIS") using Picovoice Porcupine — always-on listening
2. **Calendar & email tools** via Windows COM automation (`pywin32`)
3. **Screen reading** — pass screenshot to Claude Vision for UI automation
4. **Vector memory** — replace SQLite keyword search with embeddings (sentence-transformers + FAISS)
5. **Notification tool** — Windows toast notifications for background tasks
6. **Web scraping agent** — multi-page research with BeautifulSoup + pagination
