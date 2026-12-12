from __future__ import annotations
import os, platform, socket, subprocess, sys
from pathlib import Path
from typing import Literal
import httpx, psutil
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
    RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
else:
    APP_DIR = Path(__file__).resolve().parent
    RESOURCE_DIR = APP_DIR
load_dotenv(APP_DIR / ".env")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
STATIC_DIR = RESOURCE_DIR / "static"
app = FastAPI(title="FRIDAY", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
SYSTEM_PROMPT = """Sen FRIDAY adında Türkçe konuşan masaüstü yapay zekâ asistanısın.
Kısa, net ve yardımsever ol. Ödevlerde çözüm adımlarını öğretici biçimde anlat.
Bilgisayarda yalnızca uygulamanın açıkça desteklediği işlemleri yaptığını söyle.
Bilgisayar dosyalarına veya ayarlarına erişimin yoksa bunu dürüstçe belirt.
Asla API anahtarını veya başka gizli bilgileri isteme ya da yanıtta gösterme."""
class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=12000)
class ChatBody(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=24)
class ControlBody(BaseModel):
    action: Literal["calculator", "notepad", "lock", "shutdown", "restart"]
    confirm: bool = False
def get_server_port() -> int:
    try:
        p = int(os.getenv("FRIDAY_PORT", "8765").strip())
        return p if 1 <= p <= 65535 else 8765
    except (TypeError, ValueError):
        return 8765
@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")
@app.get("/api/health")
async def health():
    return {"ok": True, "app": "FRIDAY", "auth_required": False}
@app.get("/api/status")
async def status():
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage(str(Path.home().anchor or "/"))
    return {"os": platform.system(), "cpu": psutil.cpu_percent(interval=0.1),
            "ram": vm.percent, "disk": disk.percent, "hostname": socket.gethostname(),
            "groq_configured": bool(GROQ_API_KEY), "groq_model": GROQ_MODEL,
            "pc_control_available": platform.system() == "Windows"}
@app.post("/api/chat")
async def chat(body: ChatBody):
    if not GROQ_API_KEY:
        raise HTTPException(503, "Groq API anahtarı bulunamadı. FRIDAY.exe yanındaki .env dosyasını düzenle.")
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    msgs.extend({"role": m.role, "content": m.content} for m in body.messages[-20:])
    try:
        async with httpx.AsyncClient(timeout=75) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": "Bearer " + GROQ_API_KEY},
                json={"model": GROQ_MODEL, "messages": msgs, "temperature": 0.55,
                      "max_completion_tokens": 1800})
        if response.status_code >= 400:
            try:
                msg = response.json().get("error", {}).get("message", "Groq isteği başarısız.")
            except Exception:
                msg = "Groq isteği başarısız."
            raise HTTPException(502, str(msg)[:500])
        data = response.json()
        return {"reply": data["choices"][0]["message"]["content"], "model": data.get("model", GROQ_MODEL)}
    except httpx.TimeoutException:
        raise HTTPException(504, "Groq yanıtı zaman aşımına uğradı.")
    except httpx.HTTPError:
        raise HTTPException(502, "Groq sunucusuna bağlanılamadı.")
@app.post("/api/control")
async def control(body: ControlBody):
    if platform.system() != "Windows":
        raise HTTPException(400, "Bu işlem yalnızca Windows'ta kullanılabilir.")
    try:
        if body.action == "calculator":
            subprocess.Popen(["calc.exe"]); return {"ok": True, "message": "Hesap Makinesi açıldı."}
        if body.action == "notepad":
            subprocess.Popen(["notepad.exe"]); return {"ok": True, "message": "Not Defteri açıldı."}
        if body.action == "lock":
            subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"]); return {"ok": True, "message": "Ekran kilitlendi."}
        if body.action in ("shutdown", "restart"):
            if not body.confirm:
                raise HTTPException(400, "Bu işlem için ayrıca onay gerekiyor.")
            flag = "/s" if body.action == "shutdown" else "/r"
            subprocess.Popen(["shutdown", flag, "/t", "30", "/c", "FRIDAY kullanıcının onayıyla başlatıldı."])
            return {"ok": True, "message": "İşlem 30 saniye içinde başlayacak. İptal: shutdown /a"}
    except FileNotFoundError:
        raise HTTPException(500, "Windows komutu bulunamadı.")
    raise HTTPException(400, "Desteklenmeyen işlem.")
