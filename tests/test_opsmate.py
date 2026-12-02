import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from opsmate.bm25 import tokenize
from opsmate.chunker import split_markdown
from opsmate.evaluate import run_eval
from opsmate.rag import OpsMate


class TestOpsMate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mate = OpsMate.from_dir()

    def test_tokenize_korean_bigrams(self):
        self.assertEqual(tokenize("커넥션"), ["커넥", "넥션"])
        self.assertIn("5xx", tokenize("5xx 급증"))

    def test_chunker_splits_on_h2(self):
        cs = split_markdown("d", "# T\n## A\nx\n## B\ny")
        self.assertEqual([c.heading for c in cs], ["A", "B"])
        self.assertEqual(cs[1].id, "d#2")

    def test_answer_cites_source(self):
        a = self.mate.ask("DB 커넥션 풀이 고갈되면 어떻게 하나요?")
        self.assertFalse(a.abstained)
        self.assertEqual(a.citations[0].doc, "db-connection-pool-exhaustion")
        self.assertIn(a.citations[0].chunk_id, a.text)

    def test_abstains_out_of_scope(self):
        self.assertTrue(self.mate.ask("점심 메뉴 추천해줘").abstained)

    def test_golden_quality_gate(self):
        r = run_eval(self.mate)
        self.assertGreaterEqual(r["hit@3"], 0.9, r["misses"])
        self.assertGreaterEqual(r["abstain_accuracy"], 0.75)


if __name__ == "__main__":
    unittest.main()
