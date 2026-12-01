import socket
import threading
import time
import traceback
import webbrowser

import uvicorn


def find_free_port(start_port: int = 8000, max_tries: int = 20) -> int:
    """Find an available localhost port."""
    for port in range(start_port, start_port + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return start_port


def open_browser_later(url: str, delay: float = 1.5) -> None:
    """Open the default browser shortly after the server starts."""
    time.sleep(delay)
    webbrowser.open(url)


def main() -> None:
    try:
        port = find_free_port(8000)
        url = f"http://127.0.0.1:{port}"
        print(f"DeepResearch AI baslatiliyor: {url}")
        print("Kapatmak icin bu pencereyi kapatabilir veya Ctrl+C basabilirsiniz.")
        threading.Thread(target=open_browser_later, args=(url,), daemon=True).start()
        uvicorn.run("app.main:app", host="127.0.0.1", port=port, log_level="info")
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        input("\nHata olustu. Pencereyi kapatmak icin Enter'a basin...")


if __name__ == "__main__":
    main()
