"""Local review only; default loopback. LAN requires one explicit RFC1918 adapter IP."""
import argparse, ipaddress, threading, webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--no-open",action="store_true")
p.add_argument("--bind",default="127.0.0.1")
p.add_argument("--port",default=8798,type=int)
a=p.parse_args()
try:
    ip = ipaddress.IPv4Address(a.bind)
    assert ip==ipaddress.IPv4Address("127.0.0.1") or any(ip in ipaddress.IPv4Network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
except (ValueError, AssertionError):
    p.error("127.0.0.1 or a specific private IPv4 address is required")
class NoDirectory(SimpleHTTPRequestHandler):
    def list_directory(self,path):
        self.send_error(404); return None
base=Path(__file__).resolve().parent
with ThreadingHTTPServer((a.bind,a.port),partial(NoDirectory,directory=str(base))) as server:
    url=f"http://{a.bind}:{server.server_port}/viewer/"
    print(f"Yamanaka R8: {url}\nCtrl+C to stop.",flush=True)
    if not a.no_open: threading.Thread(target=lambda:webbrowser.open(url),daemon=True).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
