from __future__ import annotations
import argparse
import json
import sys

from .evaluate import run_eval
from .rag import OpsMate
from .server import serve


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="opsmate")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ask")
    a.add_argument("question")
    sub.add_parser("eval")
    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=8000)
    args = p.parse_args(argv)
    # 질문·평가·서버 모두 같은 검색 객체 생성 경로를 쓰므로 CLI와 브라우저의 답변 판단 기준이 일치한다.
    mate = OpsMate.from_dir()
    if args.cmd == "ask":
        r = mate.ask(args.question)
        print(r.text)
        print("\n(기권)" if r.abstained else "\n근거: " + ", ".join(c.chunk_id for c in r.citations))
    elif args.cmd == "eval":
        print(json.dumps(run_eval(mate), ensure_ascii=False, indent=2))
    else:
        serve(mate, args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
