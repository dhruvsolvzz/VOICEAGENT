# Voice Coding Assistant

A voice-controlled coding assistant built with SpeechRecognition, LangChain, and LangGraph. Speak a request; the assistant transcribes it, responds through the configured Groq model, and can create, read, list, or run files in its dedicated workspace.

## What it can do

- Accept spoken requests through your microphone.
- Create files, inspect files, and list workspace contents.
- Run Python files and report their output and errors.
- Checkpoint the conversation in MongoDB during a run. A new thread ID is created each time the app starts.

The assistant prints replies in the terminal; it does not speak them aloud.

## Requirements

- Python 3.10 or later
- A working microphone
- A reachable MongoDB instance
- A Groq API key
- Internet access for Groq and Google Speech Recognition

## Setup on Windows

Open PowerShell in the project directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install SpeechRecognition PyAudio python-dotenv langchain-core langchain-groq langgraph langgraph-checkpoint-mongodb
```

Create a `.env` file in the project root:

```dotenv
GROQ_API_KEY=your-groq-api-key
MONGO_URI=mongodb+srv://<username>:<password>@<cluster>/<database>?retryWrites=true&w=majority
```

Use your own credentials and MongoDB connection string. Keep `.env` private; it is excluded by `.gitignore`.

## Run

From the project directory:

```powershell
.\.venv\Scripts\Activate.ps1
python main.py
```

Wait for microphone calibration, then speak naturally. Press **Ctrl+C** in the terminal to stop.

## Workspace and tools

The assistant stores and operates on files in `chat_gpt/`, which is created automatically next to the application files. Its tools are:

| Tool | Purpose |
| --- | --- |
| `create_file` | Create a file in `chat_gpt/` |
| `read_file` | Read a file from `chat_gpt/` |
| `list_files` | List files in `chat_gpt/` |
| `run_python_file` | Run a `.py` file in `chat_gpt/` |

File paths are resolved relative to `chat_gpt/`; paths that resolve outside it are rejected. Python execution has a 30-second timeout.

## Security notes

- Review generated code before running it. Python files run with the same permissions as your Windows account; this is not a sandbox.
- `create_file` replaces a file if the same path already exists. Save or back up important work before asking the assistant to recreate a file.
- Do not put API keys or database credentials in prompts or source files. Store them in `.env` and never commit that file.

## Troubleshooting

- **Missing `GROQ_API_KEY` or `MONGO_URI`:** Check that `.env` is in the project root and that the variable names are spelled exactly as shown.
- **Microphone or PyAudio errors:** Check Windows microphone permissions and confirm that the selected input device is available.
- **Speech not recognized or service error:** Check your network connection and speak clearly; transcription uses Google Speech Recognition.
- **MongoDB connection error:** Verify the URI, credentials, network access rules, and that the database is reachable.
- **Python file errors:** Ask the assistant to inspect the file, or review the reported standard output, error output, and exit code.

## Project layout

```text
VOICEAGENT/
├── chat_gpt/       # Assistant-managed files (created automatically)
├── graph.py        # LangGraph workflow, model, and tools
├── main.py         # Microphone input and application entry point
├── .env            # Local credentials (do not commit)
└── .gitignore
```
