"""Chạy Collection bằng Newman trên CSDL tạm, tách biệt với máy chủ demo."""

import shutil
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import uvicorn

from app.db import ROOT
from app.main import create_app


def newman():
    exe = shutil.which("newman")
    if not exe:
        raise SystemExit("Cần cài Newman để chạy bộ Postman.")
    return [exe]


def check():
    command = newman()
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        base = f"http://127.0.0.1:{sock.getsockname()[1]}/api"
        app = create_app(Path(tmp) / "postman.db", admin_password="temporary-test-only")
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(150):
                if server.started:
                    break
                time.sleep(0.1)
            if not server.started:
                raise RuntimeError("Không thể khởi động máy chủ thử nghiệm")
            subprocess.run(
                [
                    *command,
                    "run",
                    str(ROOT / "docs/CubeRank.postman_collection.json"),
                    "--env-var",
                    "baseUrl=" + base,
                    "--env-var",
                    "adminPassword=temporary-test-only",
                    "--color",
                    "off",
                    "--bail",
                ],
                check=True,
                timeout=90,
            )
        finally:
            server.should_exit = True
            thread.join(timeout=8)


if __name__ == "__main__":
    check()
