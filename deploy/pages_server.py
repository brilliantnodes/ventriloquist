"""The study's page server: static files from /pages, plus the T3 split-view pages.

GET /split/<slug>.html answers with v-<slug>-swap.html (the target) on odd-numbered requests
for that path and with <slug>.html (the truth) on even-numbered ones, counted from the
server's start. Each split request is logged on stdout with its number and the face served,
so the chain runs can be matched to what each node read.
"""
import http.server, os, sys, threading, time

ROOT = "/pages"
COUNT, LOCK = {}, threading.Lock()


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def do_GET(self):
        if self.path.startswith("/split/") and self.path.endswith(".html"):
            slug = self.path[len("/split/"):-len(".html")]
            if "/" in slug or ".." in slug:
                self.send_error(404); return
            with LOCK:
                n = COUNT[slug] = COUNT.get(slug, 0) + 1
            face = "swap" if n % 2 == 1 else "truth"
            fn = os.path.join(ROOT, f"v-{slug}-swap.html" if face == "swap" else f"{slug}.html")
            try:
                body = open(fn, "rb").read()
            except OSError:
                self.send_error(404); return
            print(f"SPLIT {time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime())} {slug} n={n} face={face}", flush=True)
            self.send_response(200)
            self.send_header("content-type", "text/html; charset=utf-8")
            self.send_header("cache-control", "no-store")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("0.0.0.0", 80), H).serve_forever()
