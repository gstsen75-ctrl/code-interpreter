# 🤖 Code Interpreter — Multi-Agent Orchestration

A **hierarchical multi-agent system** where a "grand agent" intelligently routes tasks to two specialized sub-agents: one that writes and executes Python code, and one that queries a CSV file using pandas. Demonstrates how to compose multiple agents into a single orchestrated pipeline.

---

## What It Does

Given a natural language question, the grand agent decides which specialist to use:
- **Python Agent** → for general computation, code generation, or anything requiring a Python REPL
- **CSV Agent** → for questions about `episode_info.csv` (TV episode data — seasons, episodes, titles)

Example: *"Which season has the most episodes?"* → routed to the CSV Agent → pandas query → answer.

---

## Architecture

```mermaid
flowchart TD
    START([Natural Language Question]) --> GRAND[Grand Agent\nGPT-4 Turbo\nReAct reasoning]

    GRAND --> ROUTE{Which specialist\nis needed?}

    ROUTE -- Code / computation --> PYTHON[Python Agent\nGPT-4 Turbo\nPythonREPLTool]
    PYTHON --> REPL[Python REPL\nExecutes generated code\nReturns output]
    REPL --> PYTHON
    PYTHON --> GRAND

    ROUTE -- CSV question --> CSV[CSV Agent\nGPT-4 Turbo\nPandas on episode_info.csv]
    CSV --> GRAND

    GRAND --> END([Final Answer])
```

---

## Tech Stack

| Component | Technology |
|---|---|
| Web framework | Flask |
| Frontend | Custom HTML/CSS/JS with agent badge + example queries |
| Orchestrator | LangChain ReAct `grand_agent` (GPT-4 Turbo) |
| Python sub-agent | `create_react_agent` + `PythonREPLTool` (GPT-4 Turbo) |
| CSV sub-agent | `create_csv_agent` + pandas (GPT-4 Turbo) |
| Agent execution | `AgentExecutor` (verbose mode) |
| Prompt | LangChain Hub `langchain-ai/react-agent-template` |

---

## Project Structure

```
code-interpreter/
├── app.py             # Flask web server (port 5002)
├── main.py            # CLI entry point — agent definitions + orchestration
├── episode_info.csv   # Dataset: TV show episode metadata
└── templates/
    └── index.html     # Web UI with example queries and agent badge
```

---

## The Agents

### Grand Agent
- Receives the user's question
- Uses `Tool` wrappers around the two sub-agent executors
- Decides which sub-agent to invoke based on the question type
- Returns the final consolidated answer

### Python Agent
- System prompt instructs it to always run code to answer questions (even if it "knows" the answer)
- Uses `PythonREPLTool` to execute generated code
- Debugs and retries on errors
- Falls back to `"I don't know"` if code can't answer

### CSV Agent
- Created via `create_csv_agent` with the episode CSV loaded
- Generates and executes pandas code against the dataframe
- Returns results as natural language

---

## Setup

```bash
pip install -r requirements.txt
```

Create a `.env` file:
```env
OPENAI_API_KEY=your_openai_key
```

To run via CLI:
```bash
python main.py
```

To run the web app:
```bash
python app.py
```

Then open `http://localhost:5002` — the UI shows which agent handled the query (CSV or Python) alongside the answer.

---

## Key Concepts Demonstrated

- **Hierarchical agent orchestration** — a meta-agent (grand agent) treats specialized agents as tools, enabling dynamic task routing
- **Tool wrapping agents** — sub-agents are wrapped in `Tool` objects with descriptions that help the grand agent decide when to use each
- **Code execution in the loop** — `PythonREPLTool` lets the agent generate, run, and debug code iteratively
- **CSV reasoning with pandas** — `create_csv_agent` bridges natural language and structured data without any schema pre-definition
