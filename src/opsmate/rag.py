"""검색 -> 근거 문장 추출 -> 인용 포함 답변. 근거가 약하면 기권한다."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from pathlib import Path

from .bm25 import BM25, tokenize
from .chunker import Chunk, load_chunks

# The wheel includes resources alongside the module; source checkouts
# keep the original dataset location.
_bundled_corpus = Path(__file__).resolve().parent / "_docs"
DEFAULT_DATA = _bundled_corpus if _bundled_corpus.is_dir() else Path(__file__).resolve().parents[2] / "data" / "runbooks"
ABSTAIN_MSG = "근거 문서에서 답을 찾지 못했습니다. 담당 온콜 또는 런북 작성자에게 문의하세요."


@dataclass
class Citation:
    chunk_id: str
    doc: str
    heading: str
    score: float


@dataclass
class Answer:
    question: str
    abstained: bool
    text: str
    coverage: float
    citations: list[Citation] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


class OpsMate:
    def __init__(self, chunks: list[Chunk], min_coverage: float = 0.2, top_k: int = 3):
        self.chunks, self.min_coverage, self.top_k = chunks, min_coverage, top_k
        # 본문뿐 아니라 문서명과 섹션 제목도 색인에 넣어, 사용자가 런북 제목이나 장애 이름으로 질문해도 후보가 잡히게 한다.
        self.index = BM25([f"{c.doc} {c.title} {c.heading} {c.text}" for c in chunks])

    @classmethod
    def from_dir(cls, path: str | Path = DEFAULT_DATA, **kw) -> "OpsMate":
        return cls(load_chunks(path), **kw)

    def _coverage(self, q_tokens: list[str], chunk_idx: int) -> float:
        """질의 용어 중 이 청크가 덮는 IDF 가중 비율. 코퍼스에 없는 용어는 미충족으로 계산."""
        uniq = set(q_tokens)
        total = sum(self.index.idf(t) for t in uniq)
        hit = sum(self.index.idf(t) for t in uniq if t in self.index.tf[chunk_idx])
        return hit / total if total else 0.0

    # 운영 질문에 대해 문서에서 관련 단서를 찾는 기능입니다. 점수가 높다는 사실은 현재 장애 상태를 관측했다는 뜻은 아닙니다.
    # 답변에 근거가 있어도 실제 조치 전에는 대상 시스템과 문서 적용 범위를 확인하세요.
    def ask(self, question: str) -> Answer:
        hits = self.index.search(question, self.top_k)
        if not hits:
            return Answer(question, True, ABSTAIN_MSG, 0.0)
        q = tokenize(question)
        # 검색 1위 점수만으로 답변을 확정하지 않는다. 질의 용어가 해당 청크에 충분히 포함되었는지 별도로 평가하고 부족하면 성급한 안내를 피한다.
        cov = self._coverage(q, hits[0][0])
        if cov < self.min_coverage:
            return Answer(question, True, ABSTAIN_MSG, round(cov, 3))
        cites = [Citation(self.chunks[i].id, self.chunks[i].doc,
                          self.chunks[i].heading, round(s, 3)) for i, s in hits]
        return Answer(question, False, self._compose(q, hits[:2]), round(cov, 3), cites)

    def _compose(self, q: list[str], hits: list[tuple[int, float]]) -> str:
        qs, parts = set(q), []
        for i, _ in hits:
            c = self.chunks[i]
            cand = [(len(qs & set(tokenize(l))), n, l.strip())
                    for n, l in enumerate(c.text.splitlines()) if l.strip()]
            # 겹치는 검색어 수로 먼저 문장을 고른 후, 출력에서는 원문 줄 번호 순서를 회복한다. 관련 문장을 뽑으면서 원래 설명 흐름을 유지한다.
            top = sorted(cand, key=lambda x: (-x[0], x[1]))[:3]
            picked = [l for ov, _, l in sorted(top, key=lambda x: x[1]) if ov > 0]
            if picked:
                parts.append(f"[{c.id} · {c.heading}]\n" + "\n".join(picked))
        return "\n\n".join(parts) or ABSTAIN_MSG
