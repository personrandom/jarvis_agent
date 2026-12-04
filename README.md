# Jarvis: a local AI agent with sandboxed tools

A small command-line AI agent that runs entirely on your own machine, inspired by Tony Stark's J.A.R.V.I.S. It uses a locally hosted language model (through [Ollama](https://ollama.com)) and a handful of Python tools that let the model read files, write files, and run scripts, with guardrails around each action.

No cloud API, no API keys, and no data leaves your computer. Once the model is downloaded, it works offline.

## Files and directories in this repository

- agent.py: The python code for the JARVIS AI Agent. Works as a chatbot with access to the tools get_time, list_tools, list_files, read_file, write_file, run_python.
- Modelfile: Contains JARVIS' personality. Used once.
- requirements.txt: Contains requirement(s) to download with pip install.
- jarvis_files: The agent's sandbox. JARVIS only has access to files in this directory.

## What it does

You chat with the agent in the terminal. When a request needs an action (checking the time, reading a note, writing and running a script), the model asks for a tool, the program runs it, and the result goes back to the model, which then answers. This loop is the core pattern behind most AI agents, written here from scratch without a framework.

Example tasks:

- "What time is it?"
- "What files do you have?" / "Read todo.txt and summarize it"
- "Write a file that says hello world"
- "Write a Python script that multiplies two numbers."

## Tools

| Tool | What it does | Safety |
|---|---|---|
| `get_time` | Returns the current date and time | Read-only |
| `list_files` | Lists files in the sandbox folder | Read-only, sandboxed |
| `read_file` | Reads a text file from the sandbox | Read-only, sandboxed |
| `write_file` | Writes text to a file in the sandbox | Asks for confirmation first |
| `run_python` | Runs a Python script from the sandbox | Shows the code and asks for confirmation; 10 second timeout |

## How it works

```
You ──► agent.py ──► local AI model
            ▲               │
            │               ▼
         run tool  ◄── tool request
```

1. Your message is added to the conversation history.
2. The script sends the history plus the tool descriptions to the model.
3. The model replies with either a final answer or a structured request to use a tool.
4. If it asked for a tool, the script runs the real Python function and adds the result to the history, then calls the model again.
5. This repeats until the model gives a final answer.

The model never touches your files or runs code itself. It only requests actions, and the script decides whether they happen.

## Design decisions

- **Sandboxed file access.** Every path goes through a `safe_path` check that resolves the path and rejects anything outside the sandbox folder, which blocks tricks like `../`.
- **Confirmation lives in the tool, not the model.** `write_file` and `run_python` call a `confirm()` helper internally, so the model cannot skip it. The prompt shows what is about to happen (including a preview of the script before it runs).
- **Scripted cancel response.** When the user declines an action, the program prints its own reply instead of asking the model to respond. In testing, the small model sometimes misreported a declined write as a success or claimed it "couldn't write files," so the cancellation path doesn't depend on model behavior. Remaining tool calls from the same model response are marked as skipped.
- **Timeouts on code execution.** Scripts run in a separate process with a 10 second limit, so a runaway loop gets killed.
- **No shell.** Commands are passed to `subprocess` as a list, so arguments are never interpreted by a shell.
- **Thinking mode off.** The model's step-by-step reasoning mode is disabled for speed, since every token is slow on a CPU.

## Requirements

- Python 3.9 or newer
- [Ollama](https://ollama.com) installed and running
- A model that supports tool calling. This project was built with Qwen3.5 (`qwen3.5:2b` and `qwen3.5:4b`)
- Developed and tested on an Intel MacBook Pro (1.4 GHz i5, 8 GB RAM, CPU-only inference)

## Setup

```bash

# 1. Clone the repo
git clone https://github.com/personrandom/jarvis_agent.git
cd YOUR_REPO

# 2. Create a virtual environment and install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. Download a model (only step that needs internet). qwen3.5:2b is the AI model I used.
ollama pull qwen3.5:2b

# 4. Build the Jarvis persona from the Modelfile
ollama create jarvis -f Modelfile

# 5. Make sure the Ollama app/server is running, then start the agent
python3 agent.py
```

The sandbox folder is created automatically at `~/ollama-agents/jarvis_agent/jarvis_files`. Put any files you want the agent to read there. The path is set by the `SANDBOX` variable near the top of `agent.py`.

To use a different base model, change the `FROM` line in `Modelfile` and re-run step 4.

## Usage

Start the agent and type requests at the `YOU:` prompt. Type `exit` or `quit` to leave. When the agent wants to write a file or run a script, you will be asked `(y/n)` before anything happens.


## Known limitations

- **Speed.** On CPU-only hardware, each model call can take many seconds, and a task that uses a tool takes at least two calls.
- **Small-model reliability.** Small models sometimes choose the wrong tool, format arguments badly, or write buggy scripts. Tool errors are returned to the model as text so it can try again, but it does not always recover.
- **Context window.** Ollama's default context is 4096 tokens, shared by the persona, tool descriptions, conversation history, and tool results. In longer sessions the model can lose information from the start of the prompt.
- **Code execution is not fully isolated.** `run_python` restricts which file is launched and how long it runs, but a running script has the same permissions as your user account. The confirmation prompt, where you read the code first, is the real safeguard. Only approve code you have read.
- **Scripts cannot prompt for input.** Scripts run without keyboard input, so the agent should write scripts that take no input or use command-line arguments.


## Project structure

```
.
├── agent.py            # tools and the agent loop
├── Modelfile           # persona and model settings for Ollama
├── requirements.txt
└── README.md
```
