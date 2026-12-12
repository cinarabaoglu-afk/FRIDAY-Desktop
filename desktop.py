from __future__ import annotations
import os, shutil, sys, threading, time, urllib.error, urllib.request
from pathlib import Path

APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
os.chdir(APP_DIR)

def clear_download_mark_from_pythonnet() -> None:
    """Clear the Windows Mark-of-the-Web stream before pythonnet loads its .NET DLL."""
    if os.name != "nt":
        return
    # Windows Explorer can copy the ZIP's Zone.Identifier to every extracted
    # file. .NET Framework refuses to load Python.Runtime.dll while it has
    # this stream, reporting Loader.Initialize as unresolved.
    for dll in RESOURCE_DIR.rglob("Python.Runtime.dll"):
        try:
            os.remove(str(dll) + ":Zone.Identifier")
        except FileNotFoundError:
            pass
        except OSError:
            # If policy/AV prevents this, continue and show a useful startup error later.
            pass

clear_download_mark_from_pythonnet()

env_file = APP_DIR / ".env"
env_sample = RESOURCE_DIR / ".env.example"
if not env_file.exists() and env_sample.exists():
    shutil.copy2(env_sample, env_file)

try:
    from dotenv import load_dotenv
    load_dotenv(env_file)
    import uvicorn, webview
    import app as friday_app
except Exception as exc:
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "FRIDAY başlatılamadı",
        "Masaüstü bileşenleri yüklenemedi.\n\n"
        + str(exc)
        + "\n\nZIP dosyasını tamamen ayıklayın; FRIDAY.exe'yi _internal klasöründen ayırmayın."
    )
    root.destroy()
    raise SystemExit(1)

def wait_server(url: str, timeout: float = 30.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(url, timeout=1) as r:
                if r.status == 200:
                    return True
        except (OSError, urllib.error.URLError):
            time.sleep(0.25)
    return False

def main():
    port = friday_app.get_server_port()
    url = "http://127.0.0.1:" + str(port)
    server = uvicorn.Server(
        uvicorn.Config(
            friday_app.app,
            host="127.0.0.1",
            port=port,
            log_level="error",
            access_log=False,
        )
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    if not wait_server(url + "/api/health"):
        server.should_exit = True
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "FRIDAY",
            "Yerel servis başlatılamadı. Portu başka program kullanıyor olabilir.",
        )
        root.destroy()
        return 1

    try:
        webview.create_window(
            "FRIDAY • AI Assistant",
            url,
            width=1540,
            height=960,
            min_size=(1150, 720),
            background_color="#050504",
        )
        webview.start(gui="edgechromium", debug=False)
    except Exception as exc:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "FRIDAY",
            "Masaüstü penceresi açılamadı:\n"
            + str(exc)
            + "\n\nMicrosoft Edge WebView2 Runtime kurulu olmalı."
            + "\n\nPython.Runtime.dll hatası görürsen ZIP'in engelini kaldırıp yeniden ayıkla.",
        )
        root.destroy()
        return 1
    finally:
        server.should_exit = True
        thread.join(timeout=5)

    return 0

if __name__ == "__main__":
    raise SystemExit(main())
