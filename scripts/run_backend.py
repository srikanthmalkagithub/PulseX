from __future__ import annotations

import socket


def port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def main() -> None:
    host = "127.0.0.1"
    port = 8000
    if port_in_use(host, port):
        print("Port 8000 may already be used by another server (possibly http.server)")
    print("Run backend with:")
    print("uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload")


if __name__ == "__main__":
    main()
