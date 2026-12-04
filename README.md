# OpsMate

장애 런북·포스트모템 RAG — **근거 인용 + 근거 없으면 기권**. 외부 의존성 없음(Python 표준 라이브러리).

## 실행
```bash
cd opsmate
set PYTHONPATH=src            # PowerShell: $env:PYTHONPATH="src"
python -m opsmate.cli ask "DB 커넥션 풀이 고갈되면 어떻게 하나요?"
python -m opsmate.cli eval    # 골든셋 평가
python -m opsmate.cli serve   # http://127.0.0.1:8000
python -m unittest discover -s tests
```

설치 후에는 `python -m pip install .`을 실행하고, 다른 디렉터리에서도 `opsmate eval`로 내장 예제의 평가를 실행할 수 있습니다.

## 구조
```
data/runbooks/   합성 런북 7개 (마크다운)
src/opsmate/     chunker · bm25 · rag · evaluate · cli · server
eval/golden.json 골든셋 (답변 12 + 기권 4)
docs/            요구사항 분석서·명세서, 데이터 정의서, 개발일정표, 포트폴리오, 순서도
```

## 동작
질문 → 토큰화(한글 bigram) → BM25 상위 3 청크 → IDF 가중 커버리지 검사(미달 시 기권) → 겹침 문장 추출 → 출처 ID와 함께 답변.

## 현재 평가 (합성 데이터, 회귀 방지용)
hit@1 1.00 · hit@3 1.00 · 오기권 0.00 · 기권 정확도 1.00

문서는 [docs/](docs/) 참고.
