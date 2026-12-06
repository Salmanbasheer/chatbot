import os, json, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import httpx
from dotenv import load_dotenv

load_dotenv()
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DATABASE_PATH", ROOT.parent / "data" / "chatbot.db"))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="ChatBot Personal AI Assistant", version="2.0.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS conversations(
          id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages(
          id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL,
          role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL,
          FOREIGN KEY(conversation_id) REFERENCES conversations(id)
        );
        CREATE TABLE IF NOT EXISTS memories(
          id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT NOT NULL,
          content TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS projects(
          id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT DEFAULT '',
          status TEXT DEFAULT 'active', created_at TEXT NOT NULL
        );
        """)
init_db()

def now():
    return datetime.now(timezone.utc).isoformat()

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None

class MemoryRequest(BaseModel):
    category: str = "general"
    content: str

class ProjectRequest(BaseModel):
    name: str
    description: str = ""

SYSTEM_PROMPT = """You are ChatBot, a precise, patient personal learning and project assistant.
Help with college assignments by explaining concepts and showing reasoning, not just answers.
Teach programming, databases, languages, and Microsoft 365 step by step.
When generating code, state filenames, dependencies, how to run it, and how to test it.
Be honest about uncertainty and distinguish verified facts from assumptions.
For current facts, say when live research or sources are needed.
Use clear headings and examples. Ask one concise clarification only when essential.
Use the user's saved memory only when relevant. Do not claim to have executed code unless you actually have."""

def get_memories():
    with db() as c:
        rows = c.execute("SELECT category,content FROM memories ORDER BY id DESC LIMIT 30").fetchall()
    return "\n".join(f"- [{r['category']}] {r['content']}" for r in rows)

async def generate_answer(history, user_message):
    provider = os.getenv("AI_PROVIDER", "ollama").lower()
    if provider == "ollama":
        url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        model = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
        messages = [{"role":"system","content":SYSTEM_PROMPT + "\n\nRelevant saved memory:\n" + get_memories()}] + history + [{"role":"user","content":user_message}]
        async with httpx.AsyncClient(timeout=180) as client:
            try:
                r = await client.post(f"{url.rstrip('/')}/api/chat", json={"model":model,"messages":messages,"stream":False})
                r.raise_for_status()
                return r.json()["message"]["content"]
            except httpx.HTTPError as e:
                raise HTTPException(503, f"Could not reach Ollama at {url}. Start Ollama and download the model. Details: {e}")
    elif provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise HTTPException(503, "Set OPENAI_API_KEY in your environment.")
        base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        messages = [{"role":"system","content":SYSTEM_PROMPT + "\n\nRelevant saved memory:\n" + get_memories()}] + history + [{"role":"user","content":user_message}]
        async with httpx.AsyncClient(timeout=120) as client:
            r = await client.post(f"{base_url.rstrip('/')}/chat/completions",
                headers={"Authorization":f"Bearer {api_key}"},
                json={"model":model,"messages":messages})
            if r.status_code >= 400:
                raise HTTPException(503, f"AI provider error: {r.text[:500]}")
            return r.json()["choices"][0]["message"]["content"]
    else:
        raise HTTPException(400, "AI_PROVIDER must be 'ollama' or 'openai'.")

@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")

@app.get("/api/health")
def health():
    return {"status":"ok","app":"ChatBot","version":"2.0.0"}

@app.get("/api/conversations")
def conversations():
    with db() as c:
        rows = c.execute("SELECT id,title,created_at,updated_at FROM conversations ORDER BY updated_at DESC").fetchall()
    return [dict(r) for r in rows]

@app.get("/api/conversations/{conversation_id}")
def conversation_detail(conversation_id: str):
    with db() as c:
        conv = c.execute("SELECT * FROM conversations WHERE id=?", (conversation_id,)).fetchone()
        if not conv: raise HTTPException(404, "Conversation not found")
        msgs = c.execute("SELECT role,content,created_at FROM messages WHERE conversation_id=? ORDER BY id", (conversation_id,)).fetchall()
    return {"conversation":dict(conv),"messages":[dict(m) for m in msgs]}

@app.post("/api/chat")
async def chat(req: ChatRequest):
    msg = req.message.strip()
    if not msg: raise HTTPException(400, "Message cannot be empty")
    cid = req.conversation_id or str(uuid.uuid4())
    with db() as c:
        conv = c.execute("SELECT id FROM conversations WHERE id=?", (cid,)).fetchone()
        if not conv:
            title = msg[:55] + ("…" if len(msg)>55 else "")
            c.execute("INSERT INTO conversations VALUES(?,?,?,?)", (cid,title,now(),now()))
        history_rows = c.execute("SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT 16", (cid,)).fetchall()
        history = [{"role":r["role"],"content":r["content"]} for r in reversed(history_rows)]
        c.execute("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)", (cid,"user",msg,now()))
    answer = await generate_answer(history, msg)
    with db() as c:
        c.execute("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)", (cid,"assistant",answer,now()))
        c.execute("UPDATE conversations SET updated_at=? WHERE id=?", (now(),cid))
    return {"conversation_id":cid,"answer":answer}

@app.get("/api/memories")
def list_memories():
    with db() as c:
        rows = c.execute("SELECT * FROM memories ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]

@app.post("/api/memories")
def add_memory(req: MemoryRequest):
    if not req.content.strip(): raise HTTPException(400,"Memory cannot be empty")
    with db() as c:
        cur = c.execute("INSERT INTO memories(category,content,created_at) VALUES(?,?,?)",
                        (req.category[:40],req.content.strip(),now()))
        return {"id":cur.lastrowid,"saved":True}

@app.delete("/api/memories/{memory_id}")
def delete_memory(memory_id: int):
    with db() as c:
        cur = c.execute("DELETE FROM memories WHERE id=?", (memory_id,))
        if not cur.rowcount: raise HTTPException(404,"Memory not found")
    return {"deleted":True}

@app.get("/api/projects")
def projects():
    with db() as c:
        rows = c.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]

@app.post("/api/projects")
def add_project(req: ProjectRequest):
    if not req.name.strip(): raise HTTPException(400,"Project name required")
    pid = str(uuid.uuid4())
    with db() as c:
        c.execute("INSERT INTO projects(id,name,description,created_at) VALUES(?,?,?,?)",
                  (pid,req.name.strip(),req.description.strip(),now()))
    return {"id":pid,"created":True}

@app.delete("/api/projects/{project_id}")
def delete_project(project_id: str):
    with db() as c:
        cur = c.execute("DELETE FROM projects WHERE id=?", (project_id,))
        if not cur.rowcount: raise HTTPException(404,"Project not found")
    return {"deleted":True}
