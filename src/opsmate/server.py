"""표준 라이브러리 http.server 기반 데모 UI + /api/ask."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from .rag import OpsMate

PAGE = """<!doctype html><meta charset="utf-8"><title>OpsMate</title>
<body style="font-family:sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem">
<h1>OpsMate</h1><p>장애 런북 질문 → 근거 인용 답변 (근거 없으면 기권)</p>
<form onsubmit="go(event)"><input id="q" style="width:75%;padding:.5rem" placeholder="예: DB 커넥션 풀이 고갈되면?">
<button>질문</button></form><pre id="out" style="white-space:pre-wrap"></pre>
<script>
async function go(e) {
  e.preventDefault();
  const r = await fetch("/api/ask?q=" + encodeURIComponent(q.value));
  const j = await r.json();
  out.textContent = j.text + "\\n\\n" +
    (j.abstained ? "(기권)" : "근거: " + j.citations.map(c => c.chunk_id).join(", "));
}
</script>"""


def make_handler(mate: OpsMate):
    # 미리 만든 검색 인스턴스를 핸들러가 공유한다. 요청 때마다 런북을 다시 읽거나 색인을 구성하지 않는다.
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/api/ask":
                q = parse_qs(u.query).get("q", [""])[0]
                body = json.dumps(mate.ask(q).to_dict(), ensure_ascii=False)
                ctype = "application/json"
            else:
                body, ctype = PAGE, "text/html"
            # Content-Length는 글자 수가 아니라 실제 전송 바이트 수여야 한다. 한글이 포함돼도 맞도록 UTF-8 인코딩 이후 길이를 구한다.
            data = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    return H


def serve(mate: OpsMate, port: int = 8000) -> None:
    print(f"OpsMate on http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), make_handler(mate)).serve_forever()
