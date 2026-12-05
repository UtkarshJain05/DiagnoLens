<div align="center">
  <img src="frontend/logo1.png" alt="DiagnoLens Logo" width="104" />
  <h1>DiagnoLens</h1>
  <h3>Clinical Diagnostic Intelligence</h3>

  <p>
    <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white" />
    <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=flat-square&logo=fastapi&logoColor=white" />
    <img src="https://img.shields.io/badge/LangGraph-Orchestrated-6366F1?style=flat-square" />
    <img src="https://img.shields.io/badge/Groq-Qwen_3.8_27B-F55036?style=flat-square" />
    <img src="https://img.shields.io/badge/SQLite-WAL_Mode-003B57?style=flat-square&logo=sqlite&logoColor=white" />
  </p>

  <p>
    <a href="#-application-interface">Screenshots</a> •
    <a href="#-architecture-overview">Architecture</a> •
    <a href="#-local-setup--run-guide">Setup Guide</a> •
    <a href="#-api--deployment">API &amp; Deployment</a>
  </p>
</div>

---

🩺 **DiagnoLens** is a guardrail-strict multimodal medical AI assistant for analyzing lab reports (PDFs) and diagnostic scans (X-rays, MRIs, prescriptions). It pairs a frosted-glass Vanilla JS interface with a FastAPI + LangGraph + Groq backend, local SQLite session memory, configurable clinical depth, and optional Tavily medical literature search.

## 📸 Application Interface

<table>
  <tr>
    <td align="center"><b>Light Mode</b><br/><img src="docs/welcome_light.png" alt="DiagnoLens Light Mode" /></td>
    <td align="center"><b>Dark Mode</b><br/><img src="docs/analysis_dark.png" alt="DiagnoLens Dark Mode" /></td>
  </tr>
</table>

## 🔄 Architecture Overview

<div align="center">
  <img src="docs/system_architecture.png" alt="DiagnoLens System Architecture" width="100%" />
</div>

1. **Client (`frontend/`):** Modular Vanilla JS + frosted-glass UI sends files to `/api/upload` and streams markdown responses via Server-Sent Events (SSE) batched with `requestAnimationFrame`.
2. **API & Media (`backend/main.py`, `media.py`):** Offloads PDF parsing (`PyPDF2`, max `30` pages / `24k` chars) and JPEG fast-draft downscaling (`Pillow`, max `1280px`, `15 MB` cap) off the event loop and caches contexts under a short `context_id`.
3. **Database (`backend/database/`):** Thread-local SQLite in `WAL` mode (`chat.db`) batches session, context, last-20-message history, and memory queries into one sub-millisecond transaction (`prepare_chat_turn`).
4. **AI Pipeline (`backend/utils/`):** Cached `ChatGroq` + `TavilySearch` clients reuse persistent `httpx` connection pools through LangGraph (`async_chatbot_app`) to stream clinical findings and optional NCBI/WebMD/Mayo Clinic references.

<details>
<summary><b>🚀 Tech Stack Breakdown</b></summary>

- **Frontend:** Vanilla JS (ES Modules), HTML5, Tailwind CSS, Lucide Icons
- **Backend:** Python 3.10+, FastAPI, Uvicorn (`[standard]`), `httpx`, `PyPDF2`, `Pillow`
- **Database:** SQLite (`WAL` mode, memory-mapped I/O, indexed `sessions`, `messages`, `memory_summaries`, `upload_cache`)
- **AI & Search:** LangGraph, Groq (`qwen/qwen3.8-27b`), Optional Tavily Search

</details>

---

## 💻 Local Setup & Run Guide

### Prerequisites
- **Python 3.10+**
- **Groq API Key** (Required) — [console.groq.com](https://console.groq.com/)
- **Tavily API Key** (Optional, for **Comprehensive** search) — [tavily.com](https://tavily.com/)

### Step 1: Create & Activate Virtual Environment
Run from the project root:
```bash
python -m venv venv
```
- **Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
  *(If blocked by policy, run `Set-ExecutionPolicy -Scope Process Bypass` first.)*
- **Windows (CMD):** `venv\Scripts\activate.bat`
- **macOS / Linux:** `source venv/bin/activate`

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Add API Keys
Create `backend/.env`:
```env
GROQ_API_KEY=gsk_your_groq_api_key_here
# Optional: enables live clinical studies when Depth = Comprehensive
TAVILY_API_KEY=tvly_your_tavily_api_key_here
```

### Step 4: Start the Application
```bash
uvicorn backend.main:app --reload --port 8000
```
Open **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your browser (Swagger API UI: **[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)**).

---

## ☁️ API & Deployment

<details>
<summary><b>📡 Core API Endpoints &amp; Swagger Spec</b></summary>

Full OpenAPI specification: [`docs/swagger.json`](docs/swagger.json)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Lightweight service health check |
| `POST` | `/api/upload` | Extract PDF text or resize/encode scan image (`context_id`) |
| `POST` | `/api/chat` | Stream medical AI response over SSE |
| `GET` / `POST` | `/api/sessions` | List or create chat sessions |
| `GET` | `/api/sessions/{id}/history` | Fetch session chat history |
| `DELETE` | `/api/sessions/{id}` | Delete a session and its messages |

</details>

<details>
<summary><b>🚀 Deploy on Railway / Render (Single Unified Service)</b></summary>

Deploy the repository as one service (serves both the frontend UI and `/api/*` endpoints from a single URL — **Railway** is recommended for persistent `chat.db` volume &amp; low cold-start latency):

- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
- **Environment Variables:** `GROQ_API_KEY` (and optional `TAVILY_API_KEY`)

</details>

## 📄 License

Licensed under the MIT License — see [LICENSE](LICENSE).
