#!/usr/bin/env python3
"""
Fake WebShell (SIMULADOR)
- Acepta ?cmd=... por GET y devuelve una salida simulada
- NO ejecuta comandos del sistema
- Incluye UI web básica en /
- Incluye endpoint /shell (texto) y /api (JSON)
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from datetime import datetime
import json
import html
from pathlib import PurePosixPath

HOST = "127.0.0.1"
PORT = 8000

# ---- “Entorno” simulado ----
VUSER = "student"
VHOST = "lab-machine"
VOS = "Linux lab-machine 6.6.0-sim #1 SMP PREEMPT_DYNAMIC x86_64 GNU/Linux"
VSTART = datetime.now()

# “Sistema de ficheros” virtual mínimo (para demostrar ls/cat sin tocar disco real)
VFS = {
    "/": ["home", "etc", "var", "readme.txt"],
    "/home": [VUSER],
    f"/home/{VUSER}": ["notes.txt", "demo.log", "projects"],
    f"/home/{VUSER}/projects": ["app.py", "README.md"],
    "/etc": ["hosts", "passwd"],
    "/var": ["log"],
    "/var/log": ["syslog"],
}

VFILES = {
    "/readme.txt": "Fake WebShell (SIMULADOR)\nNo ejecuta comandos reales.\n",
    f"/home/{VUSER}/notes.txt": "Apuntes de clase:\n- HTTP GET/QueryString\n- Validación y lista blanca\n- Logs y trazabilidad\n",
    "/etc/hosts": "127.0.0.1 localhost\n",
    "/etc/passwd": f"{VUSER}:x:1000:1000:Student,,,:/home/{VUSER}:/bin/bash\n",
    f"/home/{VUSER}/projects/README.md": "# Proyecto simulado\nNada real aquí.\n",
}

VCWD = f"/home/{VUSER}"  # directorio actual simulado


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def vpath_norm(p: str) -> str:
    """Normaliza rutas POSIX en el FS virtual."""
    if not p:
        return VCWD
    p = p.strip()
    if p.startswith("/"):
        out = str(PurePosixPath(p))
    else:
        out = str(PurePosixPath(VCWD) / p)
    if out == ".":
        out = VCWD
    return out


def simulate_cmd(cmd: str) -> str:
    """
    Simula salida de comandos.
    IMPORTANTE: NO ejecuta nada del sistema.
    """
    cmd = (cmd or "").strip()
    if not cmd:
        return ""

    # Muy simple: separar por espacios, sin parsing avanzado
    parts = cmd.split()
    base = parts[0]

    # Comandos “permitidos” (simulados)
    if base == "help":
        return (
            "Comandos simulados:\n"
            "  help\n"
            "  whoami\n"
            "  hostname\n"
            "  uname -a\n"
            "  date\n"
            "  pwd\n"
            "  ls [ruta]\n"
            "  cat <ruta>\n"
        )

    if base == "whoami":
        return VUSER + "\n"

    if base == "hostname":
        return VHOST + "\n"

    if base == "uname":
        if len(parts) > 1 and parts[1] == "-a":
            return VOS + "\n"
        return "uname: opción no soportada (simulado)\n"

    if base == "date":
        # Formato tipo date (aprox) pero sin depender del SO
        return datetime.now().strftime("%a %b %d %H:%M:%S %Y") + "\n"

    if base == "pwd":
        return VCWD + "\n"

    if base == "ls":
        target = VCWD if len(parts) == 1 else vpath_norm(parts[1])
        if target in VFS:
            return "\n".join(VFS[target]) + "\n"
        if target in VFILES:
            # ls de fichero: muestra el nombre
            return PurePosixPath(target).name + "\n"
        return f"ls: cannot access '{target}': No such file or directory (simulado)\n"

    if base == "cat":
        if len(parts) < 2:
            return "cat: missing file operand (simulado)\n"
        target = vpath_norm(parts[1])
        if target in VFILES:
            return VFILES[target]
        if target in VFS:
            return f"cat: {target}: Is a directory (simulado)\n"
        return f"cat: {target}: No such file or directory (simulado)\n"

    # Todo lo demás: NO permitido / no reconocido
    return f"{base}: command not found (simulado)\n"


INDEX_HTML = f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>Fake WebShell (SIMULADOR)</title>
  <style>
    body {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace; margin: 24px; }}
    .box {{ border: 1px solid #ddd; border-radius: 8px; padding: 16px; max-width: 900px; }}
    .hint {{ color: #555; font-size: 14px; }}
    input {{ width: 100%; padding: 10px; border-radius: 6px; border: 1px solid #ccc; }}
    pre {{ background: #0b0f14; color: #d6e2ff; padding: 12px; border-radius: 8px; overflow:auto; min-height: 260px; }}
    .row {{ display:flex; gap: 12px; align-items:center; }}
    button {{ padding: 10px 14px; border-radius: 6px; border: 1px solid #ccc; background: #fff; cursor:pointer; }}
    button:hover {{ background: #f4f4f4; }}
  </style>
</head>
<body>
  <div class="box">
    <h2>Fake WebShell (SIMULADOR)</h2>
    <p class="hint">
      Acepta <code>?cmd=...</code> pero <strong>no ejecuta comandos reales</strong>. Solo devuelve salidas simuladas (lista blanca).
      Útil para explicar por qué sería peligroso si ejecutara de verdad.
    </p>

    <div class="row">
      <input id="cmd" placeholder='Prueba: help, date, whoami, ls, cat /readme.txt' />
      <button onclick="run()">Ejecutar</button>
      <button onclick="document.getElementById('cmd').value='';">Limpiar</button>
    </div>

    <p class="hint">
      Endpoints: <code>/shell?cmd=...</code> (texto), <code>/api?cmd=...</code> (JSON).
    </p>

    <pre id="out">$ </pre>
  </div>

<script>
async function run() {{
  const cmd = document.getElementById('cmd').value;
  const out = document.getElementById('out');
  out.textContent += cmd + "\\n";

  const url = "/shell?cmd=" + encodeURIComponent(cmd);
  const res = await fetch(url);
  const txt = await res.text();

  out.textContent += txt + "$ ";
  out.scrollTop = out.scrollHeight;
}}
document.getElementById('cmd').addEventListener('keydown', (e) => {{
  if (e.key === 'Enter') run();
}});
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        # Log legible para clase
        print(f"[{now_iso()}] {self.client_address[0]} {self.command} {self.path}")

    def _send(self, status: int, body: bytes, ctype: str):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        cmd = qs.get("cmd", [""])[0]

        if parsed.path == "/":
            self._send(200, INDEX_HTML.encode("utf-8"), "text/html; charset=utf-8")
            return

        if parsed.path == "/shell":
            out = simulate_cmd(cmd)
            self._send(200, out.encode("utf-8"), "text/plain; charset=utf-8")
            return

        if parsed.path == "/api":
            payload = {
                "ok": True,
                "simulated": True,
                "cmd": cmd,
                "output": simulate_cmd(cmd),
                "server_time": now_iso(),
                "started": VSTART.isoformat(timespec="seconds"),
            }
            body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
            return

        # 404 simple
        msg = f"404 Not Found: {html.escape(parsed.path)}\n".encode("utf-8")
        self._send(404, msg, "text/plain; charset=utf-8")


if __name__ == "__main__":
    print(f"Fake WebShell (SIMULADOR) en http://{HOST}:{PORT}")
    HTTPServer((HOST, PORT), Handler).serve_forever()
