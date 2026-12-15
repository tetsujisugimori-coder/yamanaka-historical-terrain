"""Owner confirmation kit: bind loopback only and serve this kit, never upload."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import webbrowser

class Handler(SimpleHTTPRequestHandler):
    def list_directory(self, path):
        self.send_error(403, "Directory listing disabled")
        return None

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(root))) as server:
        url = f"http://127.0.0.1:{server.server_port}/R14-Start.html"
        print(f"Open {url}  |  Quit with Ctrl+C", flush=True)
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
