"""Web UI lokal: `redaksi web`. Semua proses di mesin sendiri, tanpa upload ke internet."""

from __future__ import annotations

import base64
import contextlib
import json
import re
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__
from . import fields as F
from .detect import OcrUnavailable
from .redact import redact_image_bytes

MAX_BODY = 25 * 1024 * 1024  # 25 MB

PAGE = r"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>redaksi - sensor KTP lokal</title>
<style>
  :root { color-scheme: light dark; --fg: #1c2430; --bg: #f6f7f9; --card: #ffffff; --line: #d8dde4; --accent: #1769e0; --ok: #1a7f37; }
  @media (prefers-color-scheme: dark) { :root { --fg: #e6edf3; --bg: #0d1117; --card: #161b22; --line: #30363d; --accent: #4c8dff; --ok: #3fb950; } }
  * { box-sizing: border-box; }
  body { margin: 0; font: 15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: var(--fg); background: var(--bg); }
  main { max-width: 980px; margin: 0 auto; padding: 28px 18px 60px; }
  h1 { font-size: 26px; margin: 0 0 4px; }
  p.lead { margin: 0 0 20px; opacity: .8; }
  .card { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 18px; }
  #drop { border: 2px dashed var(--line); border-radius: 12px; padding: 26px; text-align: center; cursor: pointer; }
  #drop.hover { border-color: var(--accent); }
  #drop input { display: none; }
  .row { display: flex; flex-wrap: wrap; gap: 10px 18px; align-items: center; margin-top: 14px; }
  label { font-size: 14px; }
  select, input[type=text] { padding: 6px 8px; border: 1px solid var(--line); border-radius: 8px; background: var(--card); color: var(--fg); font: inherit; }
  button { padding: 9px 18px; border: 0; border-radius: 9px; background: var(--accent); color: #fff; font: inherit; font-weight: 600; cursor: pointer; }
  button[disabled] { opacity: .5; cursor: default; }
  button.ghost { background: transparent; color: var(--accent); border: 1px solid var(--accent); }
  .panes { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 16px; }
  @media (max-width: 720px) { .panes { grid-template-columns: 1fr; } }
  .pane { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 10px; }
  .pane h2 { font-size: 13px; text-transform: uppercase; letter-spacing: .04em; opacity: .7; margin: 2px 0 8px; }
  .pane img { width: 100%; height: auto; border-radius: 8px; display: block; }
  .empty { padding: 40px 10px; text-align: center; opacity: .6; font-size: 14px; }
  #status { margin-top: 12px; font-size: 14px; min-height: 20px; }
  #status.err { color: #c62828; }
  #status.ok { color: var(--ok); }
  details { margin-top: 12px; }
  summary { cursor: pointer; font-size: 14px; }
  code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; }
  .foot { margin-top: 18px; font-size: 13px; opacity: .7; }
</style>
</head>
<body>
<main>
  <h1>redaksi <span style="font-weight:400;font-size:15px;opacity:.6">v__VERSION__</span></h1>
  <p class="lead">Tutup NIK, nama, alamat, dan data lain di foto KTP. Semua diproses di komputer ini: tidak ada gambar yang dikirim ke server mana pun.</p>

  <div class="card">
    <div id="drop" tabindex="0">
      <strong>Klik atau tarik foto KTP ke sini</strong><br>
      <span style="font-size:13px;opacity:.7">JPG / PNG / WEBP. Contoh: <a href="#" id="pakai-contoh">coba dengan KTP sintetis</a> (butuh OCR).</span>
      <input type="file" id="file" accept="image/*">
    </div>

    <div class="row">
      <label>Preset
        <select id="preset">
          <option value="standar" selected>standar (nama &amp; foto dibiarkan)</option>
          <option value="semua">semua (teks + foto)</option>
          <option value="nik">nik saja</option>
        </select>
      </label>
      <label>Model tutup
        <select id="fill">
          <option value="hitam" selected>blok hitam</option>
          <option value="mosaik">mosaik</option>
        </select>
      </label>
      <button id="go" disabled>Sensor</button>
      <button id="unduh" class="ghost" disabled>Unduh hasil</button>
    </div>

    <details>
      <summary>Atur manual</summary>
      <div class="row">
        <label>Sensor field: <input type="text" id="sensor" placeholder="nik,alamat"></label>
        <label>Biarkan field: <input type="text" id="biarkan" placeholder="nama,foto"></label>
        <label><input type="checkbox" id="foto" checked> ikut sensor area foto</label>
      </div>
      <div class="foot">Isi salah satu (sensor atau biarkan); bila keduanya kosong, preset yang dipakai.</div>
    </details>

    <div id="status"></div>
  </div>

  <div class="panes">
    <div class="pane"><h2>Asli</h2><div id="orig" class="empty">Belum ada gambar</div></div>
    <div class="pane"><h2>Hasil sensor</h2><div id="hasil" class="empty">Belum ada hasil</div></div>
  </div>
  <div class="foot" id="laporan"></div>
</main>
<script>
const $ = (id) => document.getElementById(id);
let currentDataUrl = null, currentName = "ktp", resultUrl = null;

function setStatus(text, cls) { const s = $("status"); s.textContent = text; s.className = cls || ""; }

function showImage(containerId, url) {
  const c = $(containerId);
  c.className = "";
  c.innerHTML = `<img alt="">`;
  c.querySelector("img").src = url;
}

async function loadFile(file) {
  if (!file) return;
  currentName = (file.name || "ktp").replace(/\.[^.]+$/, "");
  const reader = new FileReader();
  reader.onload = () => {
    currentDataUrl = reader.result;
    showImage("orig", currentDataUrl);
    $("go").disabled = false;
    $("unduh").disabled = true;
    $("hasil").className = "empty"; $("hasil").textContent = "Belum ada hasil";
    $("laporan").textContent = "";
    setStatus("");
  };
  reader.readAsDataURL(file);
}

$("file").addEventListener("change", (e) => loadFile(e.target.files[0]));
const drop = $("drop");
drop.addEventListener("click", () => $("file").click());
drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("hover"); });
drop.addEventListener("dragleave", () => drop.classList.remove("hover"));
drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("hover"); loadFile(e.dataTransfer.files[0]); });

$("pakai-contoh").addEventListener("click", async (e) => {
  e.preventDefault();
  setStatus("Membuat KTP sintetis...");
  const r = await fetch("/api/contoh");
  if (!r.ok) { setStatus("Gagal membuat contoh: " + (await r.text()), "err"); return; }
  const blob = await r.blob();
  const file = new File([blob], "ktp-sintetis.png", { type: "image/png" });
  loadFile(file);
  setStatus("");
});

$("go").addEventListener("click", async () => {
  if (!currentDataUrl) return;
  $("go").disabled = true;
  setStatus("Memproses (OCR lokal, bisa beberapa detik)...");
  try {
    const body = {
      image: currentDataUrl,
      preset: $("preset").value,
      fill: $("fill").value,
      sensor: $("sensor").value.trim(),
      biarkan: $("biarkan").value.trim(),
      foto: $("foto").checked,
    };
    const r = await fetch("/api/redact", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
    const data = await r.json();
    if (!r.ok || !data.ok) throw new Error(data.error || "gagal memproses");
    resultUrl = data.image;
    showImage("hasil", resultUrl);
    $("unduh").disabled = false;
    const rep = data.report || {};
    const got = Object.keys(rep.redacted || {}).join(", ") || "-";
    const miss = (rep.not_found || []).join(", ");
    $("laporan").textContent = "Disensor: " + got + (miss ? " | tidak ditemukan: " + miss : "") + " | backend: " + (rep.backend || "-");
    setStatus("Selesai. Periksa hasilnya sebelum dikirim.", "ok");
  } catch (err) {
    setStatus("Error: " + err.message, "err");
  } finally {
    $("go").disabled = false;
  }
});

$("unduh").addEventListener("click", () => {
  if (!resultUrl) return;
  const a = document.createElement("a");
  a.href = resultUrl;
  a.download = currentName + ".redaksi.jpg";
  a.click();
});
</script>
</body>
</html>
"""


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


class Handler(BaseHTTPRequestHandler):
    server_version = f"redaksi/{__version__}"

    def log_message(self, fmt, *args):  # senyap: jangan cetak setiap request
        return

    # ---------- util ----------
    def _send(self, status: int, body: bytes, ctype: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with contextlib.suppress(BrokenPipeError):  # pragma: no cover
            self.wfile.write(body)

    def _json(self, status: int, obj: dict) -> None:
        self._send(
            status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8"
        )

    # ---------- routes ----------
    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            html = PAGE.replace("__VERSION__", __version__).encode("utf-8")
            self._send(200, html, "text/html; charset=utf-8")
        elif path == "/api/fields":
            self._json(
                200,
                {"fields": list(F.FIELD_ORDER), "presets": F.PRESETS, "descriptions": F.FIELD_DESCRIPTIONS},
            )
        elif path == "/api/contoh":
            from .contoh import draw_ktp

            with tempfile.TemporaryDirectory(prefix="redaksi-contoh-") as td:
                img_path = Path(td) / "ktp.png"
                draw_ktp(img_path)
                data = img_path.read_bytes()
            self._send(200, data, "image/png")
        else:
            self._json(404, {"ok": False, "error": "tidak ditemukan"})

    def do_POST(self):
        path = self.path.split("?")[0]
        if path != "/api/redact":
            self._json(404, {"ok": False, "error": "tidak ditemukan"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                self._json(
                    413 if length > MAX_BODY else 400, {"ok": False, "error": "ukuran gambar tidak didukung"}
                )
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            image = payload.get("image") or ""
            m = re.match(r"^data:[^;]+;base64,(.*)$", image, re.S)
            raw = base64.b64decode(m.group(1) if m else image)

            sensor = (payload.get("sensor") or "").strip() or None
            keep = (payload.get("biarkan") or "").strip() or None
            preset = payload.get("preset") or "semua"
            fill = payload.get("fill") or "hitam"
            foto = payload.get("foto", True)

            out, report = redact_image_bytes(
                raw,
                sensor=sensor,
                keep=keep,
                preset=preset,
                foto=bool(foto),
                fill_mode=fill,
            )
            self._json(200, {"ok": True, "image": "data:image/jpeg;base64," + _b64(out), "report": report})
        except (ValueError, OcrUnavailable) as exc:
            self._json(400, {"ok": False, "error": str(exc)})
        except Exception as exc:  # pragma: no cover - jaga server tetap hidup
            self._json(500, {"ok": False, "error": f"kesalahan server: {exc}"})


def make_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), Handler)


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    httpd = make_server(host, port)
    url = f"http://{host}:{port}/"
    print(f"redaksi web jalan di {url}")
    print("Semua proses di komputer ini. Tekan Ctrl+C untuk berhenti.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nberhenti.")
    finally:
        httpd.server_close()
