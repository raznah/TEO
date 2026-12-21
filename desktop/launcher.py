"""Windows tray host. Run through the packaged TEO.exe."""
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import webbrowser

from waitress import create_server
from desktop import updates
from teo import create_app
from teo.knowledge.inventory import stop_scans

HOME = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "TEO"
VERSIONS = HOME / "versions"
SETTINGS = HOME / "settings.json"


def serve(tag, status=None):
    app = create_app()
    app.config.update(DEBUG=False, TRUSTED_HOSTS=["127.0.0.1"], DESKTOP_VERSION=tag)
    @app.get("/desktop/update-status")
    def update_status():
        text = status() if status else "Waiting for update check"
        return {"version": tag, "status": text}, 200, {"Cache-Control": "no-store"}

    server = create_server(app, host="127.0.0.1", port=0, threads=6)
    url = f"http://127.0.0.1:{server.effective_port}/"
    threading.Thread(target=server.run, daemon=True).start()
    return server, url


def launch(path):
    subprocess.Popen([str(path)], env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})


def tray(config):
    import pystray
    from PIL import Image

    tag = config["version"]
    public = config["public"]
    wake, stop = threading.Event(), threading.Event()
    state = {"restart": False, "status": "Ready"}
    if not SETTINGS.exists():
        SETTINGS.write_text('{"automatic_updates": true}\n', encoding="utf-8")
    try:
        enabled = json.loads(SETTINGS.read_text(encoding="utf-8")).get("automatic_updates") is True
    except (ValueError, AttributeError):
        enabled = False

    state["status"] = "Checking GitHub…" if enabled else "Automatic updates off"
    server, url = serve(tag, lambda: state["status"])
    (HOME / "port").write_text(str(server.effective_port), encoding="ascii")

    def open_dashboard(icon=None, item=None):
        webbrowser.open(url)

    def quit_app(icon, item):
        stop.set()
        wake.set()
        icon.stop()

    def restart(icon, item):
        state["restart"] = True
        quit_app(icon, item)

    def refresh(icon, item):
        wake.set()

    def worker():
        if enabled:
            wake.set()
        while not stop.is_set():
            if not wake.wait(21600 if enabled else None) and not enabled:
                continue
            wake.clear()
            if stop.is_set():
                break
            try:
                state["status"] = "Checking GitHub…"
                icon.update_menu()
                pending = updates.check(VERSIONS, tag, public)
                state["status"] = f"{pending} ready · Restart" if pending else "Up to date"
                if pending and not stop.is_set():
                    icon.notify(f"{pending} is ready. Restart TEO to apply it.", "TEO")
            except Exception:
                logging.exception("Update check failed")
                state["status"] = "Update failed · See desktop.log"
            if not stop.is_set():
                icon.update_menu()

    item = pystray.MenuItem
    icon = pystray.Icon("TEO", Image.open(Path(sys._MEIPASS) / "TEO.ico"), f"TEO {tag}",
                        pystray.Menu(item("Open TEO", open_dashboard, default=True),
                                     item(lambda _: state["status"], None, enabled=False),
                                     item("Check for updates", refresh),
                                     item("Restart", restart), item("Exit", quit_app)))

    def setup(icon):
        icon.visible = True
        threading.Thread(target=worker, daemon=True).start()
        open_dashboard()

    try:
        icon.run(setup)
    finally:
        stop.set()
        wake.set()
        stop_scans()
        server.task_dispatcher.shutdown(timeout=2)
        server.close()
        (HOME / "port").unlink(missing_ok=True)
    return state["restart"]


def main():
    HOME.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=HOME / "desktop.log", level=logging.WARNING)
    config = json.loads((Path(sys._MEIPASS) / "desktop.json").read_text(encoding="utf-8"))
    if "--smoke-test" in sys.argv:
        from urllib.request import urlopen
        server, url = serve(config["version"])
        for page, marker in [("", b"daily-catch"), ("fishing", b"Spectral Jellyfish"),
                             ("static/js/intelligence.js", b"data-clock")]:
            with urlopen(url + page, timeout=8) as response:
                if marker not in response.read():
                    raise RuntimeError(f"Missing packaged resource: {page}")
        server.task_dispatcher.shutdown(timeout=2)
        server.close()
        return
    import msvcrt
    with (HOME / "instance.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            for _ in range(40):
                try:
                    port = int((HOME / "port").read_text(encoding="ascii"))
                    if 0 < port < 65536:
                        webbrowser.open(f"http://127.0.0.1:{port}/")
                        return
                except (OSError, ValueError):
                    pass
                time.sleep(.1)
            return
        target = updates.installed(VERSIONS, config["version"], config["public"])
        if not target:
            if not tray(config):
                return
            target = updates.installed(VERSIONS, config["version"], config["public"])
    launch(target or sys.executable)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import ctypes
        logging.exception("Startup failure")
        if "--smoke-test" in sys.argv:
            sys.exit(1)
        ctypes.windll.user32.MessageBoxW(None, f"Could not start TEO. See {HOME}\\desktop.log", "TEO", 16)
