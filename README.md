# MCP Knowledge Assistant
Local-first Python agent with 10 dynamically discovered MCP tools, LangGraph, Ollama, FastAPI and Streamlit. No paid LLM API required. GitHub requests need internet; notes and SQL work locally.

## Windows quick start
Install Python 3.11 and Ollama (https://ollama.com/download). Open PowerShell in this extracted folder. Run:

```powershell
ollama pull qwen3:4b
powershell -ExecutionPolicy Bypass -File setup.ps1
powershell -ExecutionPolicy Bypass -File run.ps1
```
Ollama must be running. Open http://localhost:8501. For a stronger model on a 16 GB+ laptop, pull qwen3:8b and edit LLM_MODEL in .env. Restart backend after changes.

## Manual startup (three terminals, after setup)
```powershell
.\.venv\Scripts\python.exe -m mcp_server.server
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
.\.venv\Scripts\python.exe -m streamlit run frontend/streamlit_app.py
```
Run one command per terminal in order. API docs: http://localhost:8000/docs. Stop with Ctrl+C in each terminal. On Linux/macOS create a venv, install requirements, copy .env.example to .env, run seed script and use `python` in place of the Windows executable.

## Architecture
Streamlit -> FastAPI -> LangGraph agent -> Ollama (tool selection) -> MCP client -> Streamable HTTP MCP server -> notes / GitHub REST API / SQLite. Tool results return to the model until a final answer is generated. Memory is in-process and resets on backend restart.

## Try these queries
- Search my notes for FastAPI.
- Read rag.md.
- Show completed projects in the database.
- Read README.md from fastapi/fastapi on GitHub.
- Compare my FastAPI notes with the GitHub README.

## Tests
After setup: `.\.venv\Scripts\python.exe -m pytest -q`.

## Configuration and limitations
Default Qwen3 4B is chosen for laptop use; tool selection may be less reliable than 8B. Optional GitHub token increases rate limits; use a minimally scoped token. Optional OpenAI-compatible provider: set LLM_PROVIDER=openai_compatible and configure model, URL and key. Cloud providers may charge or receive tool data. Keep local services on loopback; no authentication is implemented. SQL is limited to the sample projects table. Notes are keyword search, TXT/MD only, with bounded output. Persistent memory, PDF/RAG, token streaming, DeepEval, Docker and production authentication are not included in this MVP. The package has not been tested against a running Ollama instance or installed dependency stack in the build environment. Dependency versions are ranges, not a verified lockfile.
