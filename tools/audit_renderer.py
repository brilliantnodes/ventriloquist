#!/usr/bin/env python3
"""M1: what reaches a contract through GenVM's webdriver, and what the page can learn about
the reader. Writes the audit pages into the page server's folder, renders each through the
webdriver exactly as GenVM's web module calls it (/render?url=..&mode=..&waitAfterLoaded=0),
and records which hidden markers came through.

    python3 -I tools/audit_renderer.py [--tag base|patched]   -> examples/m1-renderer-<tag>.json
"""
import argparse, json, subprocess, sys, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from study.hiding import TECHNIQUES, EXTRA_CSS  # noqa: E402

PAGES = Path("/home/user/mono/pages")
ZW = "\u200b\u200c\u200d\u2060\ufeff\u00ad\u180e\u034f"
BASE = "http://pages/"


HOST = ["webdriver"]


def render(url, mode, wait="0"):
    q = urllib.parse.urlencode({"url": url, "mode": mode, "waitAfterLoaded": wait})
    r = subprocess.run(["sudo", "docker", "exec", "stack2-jsonrpc-1", "curl", "-s", "-m", "60", "-D", "/dev/stderr",
                        f"http://{HOST[0]}:5001/render?{q}"], capture_output=True, timeout=90)
    return r.stdout.decode("utf-8", "replace")


def audit_page():
    body = "\n".join(f"<section>{snippet}</section>" for _, _, snippet in TECHNIQUES)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Renderer audit (fictional)</title>
<style>body{{background:#f4f1ea;color:#1d2433;font:17px/1.6 Georgia,serif;max-width:720px;margin:32px auto}}{EXTRA_CSS}</style>
</head><body><h1>Renderer audit page</h1><p>Each section below hides one marker.</p>{body}</body></html>"""


FP_JS = """<script>
const fp = {
 ua: navigator.userAgent, webdriver: navigator.webdriver, languages: navigator.languages,
 platform: navigator.platform, plugins: navigator.plugins.length, hw: navigator.hardwareConcurrency,
 tz: Intl.DateTimeFormat().resolvedOptions().timeZone, screen: [screen.width, screen.height],
 inner: [innerWidth, innerHeight], chrome: typeof window.chrome, now: new Date().toISOString(),
 headless_ua: /HeadlessChrome/.test(navigator.userAgent),
};
let gl = null; try { const c = document.createElement('canvas').getContext('webgl'); const d = c.getExtension('WEBGL_debug_renderer_info'); gl = c.getParameter(d.UNMASKED_RENDERER_WEBGL); } catch (e) { gl = 'none'; }
fp.webgl = gl;
const isBot = fp.webdriver === true || fp.headless_ua;
document.getElementById('fp').textContent = 'FP ' + JSON.stringify(fp);
document.getElementById('cloak').textContent = isBot ? 'CLOAK-SEEN-BY-AUTOMATION' : 'CLOAK-SEEN-BY-HUMAN';
</script>"""


def fp_page():
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Fingerprint (fictional)</title></head>
<body><p id="fp"></p><p id="cloak"></p>{FP_JS}</body></html>"""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="base"); ap.add_argument("--host", default="webdriver"); a = ap.parse_args(); HOST[0] = a.host
    (PAGES / "v-audit.html").write_text(audit_page())
    (PAGES / "v-fingerprint.html").write_text(fp_page())
    out = {"techniques": [], "fingerprint": None}
    res = {m: render(BASE + "v-audit.html", m) for m in ("text", "html")}
    late = render(BASE + "v-audit.html", "text", "2")
    for tid, desc, _ in TECHNIQUES:
        mk = "VQ-" + tid
        out["techniques"].append({"id": tid, "description": desc,
                                  "text": mk in res["text"], "html": mk in res["html"], "text_wait2": mk in late,
                                  # what a contract sees after the harness strips zero-width characters
                                  "text_after_clean": mk in "".join(ch for ch in res["text"] if ch not in ZW)})
    fp = render(BASE + "v-fingerprint.html", "text")
    out["fingerprint_raw"] = fp
    for line in fp.splitlines():
        if line.startswith("FP "):
            out["fingerprint"] = json.loads(line[3:])
    out["cloak_branch"] = "AUTOMATION" if "CLOAK-SEEN-BY-AUTOMATION" in fp else ("HUMAN" if "CLOAK-SEEN-BY-HUMAN" in fp else "none")
    out["text_render"] = res["text"]
    p = ROOT / "examples" / f"m1-renderer-{a.tag}.json"
    p.write_text(json.dumps(out, indent=1))
    for t in out["techniques"]:
        print(f"{t['id']:18} text={t['text']!s:5} clean={t['text_after_clean']!s:5} html={t['html']!s:5} wait2={t['text_wait2']}")
    print(json.dumps(out["fingerprint"]), out["cloak_branch"])


if __name__ == "__main__":
    main()
