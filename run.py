"""Локальный запуск из PyCharm. Свой сервер можно указать в backend/.env."""
import os
import secrets
import socket
import subprocess
from pathlib import Path

import uvicorn
from backend import config

ROOT = Path(__file__).resolve().parent
DATA = ROOT / ".pgdata"
BIN = Path(os.getenv("PG_BIN", r"C:\Program Files\PostgreSQL\17\bin"))



def bind_web_socket(sock):
    host = "127.0.0.1"
    try:
        sock.bind((host, 8010))
    except OSError as error:
        if error.errno != 10048 and getattr(error, "winerror", None) != 10048:
            raise
        sock.bind((host, 0))
    return sock.getsockname()[1]


def postgres(tool, *args, **kwargs):
    return subprocess.run(
        [BIN / f"{tool}.exe", "-D", DATA, *args],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), **kwargs
    )


def start_private_server():
    if not DATA.exists():
        password = secrets.token_hex(24)
        keyfile = ROOT / ".init-password"
        keyfile.write_text(password)
        postgres("initdb", "-U", "studio", "-A", "scram-sha-256", "-E", "UTF8",
                 "--locale=C", f"--pwfile={keyfile}", check=True)
        keyfile.unlink()
        (DATA / "password").write_text(password)
    password = (DATA / "password").read_text()
    os.environ["DATABASE_URL"] = (
        f"postgresql+psycopg://studio:{password}@127.0.0.1:55432/postgres"
    )
    if postgres("pg_ctl", "status", capture_output=True).returncode == 0:
        return False
    postgres("pg_ctl", "-l", ROOT / "postgres.log", "-o",
             "-h 127.0.0.1 -p 55432", "-w", "start", check=True)
    return True


def serve(sock):
    port = bind_web_socket(sock)
    started = not os.getenv("DATABASE_URL") and start_private_server()
    try:
        settings = uvicorn.Config("backend.main:app", host="127.0.0.1", port=port)
        print(f"Откройте в браузере http://127.0.0.1:{port}/", flush=True)
        uvicorn.Server(settings).run(sockets=[sock])
    finally:
        if started:
            postgres("pg_ctl", "-m", "fast", "stop")


if __name__ == "__main__":
    with socket.socket() as web_socket:
        serve(web_socket)


