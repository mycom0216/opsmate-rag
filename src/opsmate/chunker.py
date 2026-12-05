"""Markdown 런북을 '## 제목' 단위 청크로 분할한다."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    id: str
    doc: str
    heading: str
    text: str
    title: str = ""


def split_markdown(doc: str, text: str) -> list[Chunk]:
    chunks: list[Chunk] = []
    heading, buf, title = "개요", [], ""

    # 본문이 있는 구간만 청크로 저장한다. 문서 이름과 문서 내 순번으로 인용 ID를 만들어 답변에서 원문 섹션을 찾을 수 있다.
    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            chunks.append(Chunk(f"{doc}#{len(chunks) + 1}", doc, heading, body, title))

    for line in text.splitlines():
        if line.startswith("## "):
            flush()
            heading, buf[:] = line[3:].strip(), []
        elif line.startswith("# "):
            title = line[2:].strip()
        else:
            buf.append(line)
    flush()
    return chunks


def load_chunks(root: str | Path) -> list[Chunk]:
    out: list[Chunk] = []
    # 파일 순서를 고정해 같은 코퍼스에서 인덱스와 인용 순서가 실행마다 흔들리지 않게 한다.
    for p in sorted(Path(root).glob("*.md")):
        out.extend(split_markdown(p.stem, p.read_text(encoding="utf-8")))
    return out
