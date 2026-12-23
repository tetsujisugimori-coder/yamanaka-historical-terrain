"""Bind the private local test server before opening the browser."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import webbrowser

p=argparse.ArgumentParser()
p.add_argument('--no-open', action='store_true')
q=p.parse_args()
base=Path(__file__).resolve().parent
handler=partial(SimpleHTTPRequestHandler,directory=str(base))
with ThreadingHTTPServer(('127.0.0.1',8796),handler) as server:
    url='http://127.0.0.1:8796/viewer/'
    print('R6:',url,'\nCtrl+C to stop.',flush=True)
    if not q.no_open:
        threading.Thread(target=lambda:webbrowser.open(url),daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
