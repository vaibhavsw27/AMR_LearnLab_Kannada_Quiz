"""AMR LearnLab local server: serves the web app and an on-device Kannada speech recogniser.

    .venv\\Scripts\\python server.py            (or double-click start.bat)

Open http://localhost:8000. Kannada voice answers are transcribed on this computer by a Whisper model
fine-tuned for Kannada (vasista22/whisper-kannada-small, IIT Madras, Apache-2.0; CTranslate2 int8
conversion ukta-app/whisper-kannada-ct2), so they do not depend on the browser's online speech service.
If faster-whisper or the model is missing, the app still runs and falls back to the browser service.

    python server.py --download   fetch the model into models/ (about 250 MB, once)
    python server.py --port 8001  use another port
"""
import argparse, http.server, json, os, sys, threading, time, urllib.parse, webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT / "app"
MODEL_REPO = "ukta-app/whisper-kannada-ct2"
MODEL_DIR = ROOT / "models" / "whisper-kannada-ct2"
SAMPLE_RATE = 16000
MAX_SECONDS = 20                      # longest clip accepted
MAX_BYTES = SAMPLE_RATE * 4 * MAX_SECONDS

state = {"status": "loading", "error": "", "model": None, "lock": threading.Lock()}


def load_model():
    try:
        from faster_whisper import WhisperModel
        import numpy as np
    except ImportError:
        state.update(status="unavailable", error="faster-whisper is not installed (run setup.bat)")
        return
    if not (MODEL_DIR / "model.bin").exists():
        state.update(status="unavailable", error="model not downloaded (run: python server.py --download)")
        return
    try:
        t = time.time()
        model = WhisperModel(str(MODEL_DIR), device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
        list(model.transcribe(np.zeros(SAMPLE_RATE, dtype=np.float32), language="kn", vad_filter=True)[0])  # warm-up
        state.update(model=model, status="ready")
        print(f"Kannada speech model ready ({time.time() - t:.1f} s)")
    except Exception as e:  # keep the app usable with the browser fallback
        state.update(status="unavailable", error=f"model failed to load: {e}")


def transcribe(pcm_bytes):
    import numpy as np
    audio = np.frombuffer(pcm_bytes, dtype="<f4").astype(np.float32)
    t = time.time()
    with state["lock"]:
        # vad_filter drops non-speech: without it Whisper invents words for silence or noise.
        segments, _ = state["model"].transcribe(audio, language="kn", beam_size=1, vad_filter=True,
                                                condition_on_previous_text=False, without_timestamps=True)
        text = " ".join(s.text.strip() for s in segments).strip()
    return {"text": text, "ms": round((time.time() - t) * 1000), "seconds": round(len(audio) / SAMPLE_RATE, 2)}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(APP), **k)

    def log_message(self, fmt, *args):
        if "/api/" in (self.path or ""):
            sys.stderr.write("%s\n" % (fmt % args))

    def send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        if not self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self):
        if urllib.parse.urlparse(self.path).path == "/api/asr/status":
            return self.send_json(200, {"status": state["status"], "error": state["error"], "languages": ["kn"],
                                        "model": "whisper-kannada-small (IIT Madras), int8, on this computer"})
        return super().do_GET()

    def do_POST(self):
        if urllib.parse.urlparse(self.path).path != "/api/asr/transcribe":
            return self.send_json(404, {"error": "not found"})
        if state["status"] != "ready":
            return self.send_json(503, {"error": state["error"] or "model is still loading"})
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_BYTES or n % 4:
            return self.send_json(400, {"error": "send 16 kHz mono float32 audio, at most %d s" % MAX_SECONDS})
        try:
            return self.send_json(200, transcribe(self.rfile.read(n)))
        except Exception as e:
            return self.send_json(500, {"error": str(e)})


def download():
    from huggingface_hub import snapshot_download
    print(f"Downloading {MODEL_REPO} (about 250 MB) to {MODEL_DIR} ...")
    snapshot_download(MODEL_REPO, local_dir=str(MODEL_DIR))
    print("Done.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--download", action="store_true", help="download the Kannada model and exit")
    ap.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = ap.parse_args()
    if args.download:
        return download()
    threading.Thread(target=load_model, daemon=True).start()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), Handler)  # this computer only
    url = f"http://localhost:{args.port}"
    print(f"AMR LearnLab running at {url}  (Ctrl + C to stop)")
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
