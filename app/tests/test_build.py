import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import build
import resources


def doc(i, line, annotation):
    return dict(id=i, title="Example", year=2020 + i, sentences=[[line, annotation]])


class Pipeline(unittest.TestCase):
    def test_spans(self):
        d = doc(3, "🌿 We sail.", "We/PRON sail/VERB")
        d["sentences"].append(["Red sails!", "Red/ADJ sails/sail/NOUN"])
        docs, occ, keys = build.corpus([d])
        for pid, a, b, start, end, word in occ:
            self.assertEqual(docs[pid][3][a:b], word)
            self.assertIn(word, docs[pid][3][start:end])
        self.assertEqual(keys[-1], ("sails", "sail", "NOUN"))

    def test_invalid_alignment(self):
        for tag in ["Tree/NOUN", "leaf/NOUN", "Leaf/Z", "Leaf/NOUN a/DET"]:
            with self.assertRaises(ValueError):
                build.corpus([doc(1, "Leaf", tag)])
        with self.assertRaises(ValueError):
            build.corpus([doc(1, "Leaf", "Leaf/NOUN")] * 2)

    def test_rates(self):
        self.assertAlmostEqual(build.signed_g(2, 0, 2, 2), 8 * math.log(2))
        self.assertAlmostEqual(build.signed_g(0, 2, 2, 2), -8 * math.log(2))
        self.assertEqual(build.signed_g(2, 3, 4, 6), 0)
        self.assertEqual(build.signed_g(2, 3, 2, 3), 0)
        s = build.keyness(6, 5, 0, 0, [8, 3, 120, 200, 10])
        self.assertEqual(s[6:9], [1, 50000, 0])
        self.assertAlmostEqual(s[9], math.log2(20))

    def test_external(self):
        key = ("draw", "VERB")
        r = build.external_rate(key, {1: 3, 2: 1}, {1: 25, 2: 50}, {key: 10000})
        self.assertAlmostEqual(r[-1], 2)
        self.assertIsNone(build.external_rate(key, {1: 3}, {1: 25}, {key: 0})[4])

    def test_form_comparison_and_missing_tables(self):
        target = [doc(7, "Light! Light.", "Light/VERB Light/NOUN")]
        ref = [doc(2, "You", "You/PRON"), doc(3, "Light", "Light/NOUN")]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            data = dict(name="</script>", target=target, reference=ref)
            (path / "corpus.json").write_text(json.dumps(data), encoding="utf8")
            result = build.analyze(path)
            self.assertEqual(result["totals"], [1, 1, 2, 2, 2])
            self.assertEqual(result["topics"], [])
            for _, stats in result["facets"]["form"]:
                self.assertEqual(stats[:4], [2, 1, 1, 1])
            self.assertEqual(result["facets"]["lemma"][1][1][:4], [1, 1, 0, 0])
            self.assertIn(r"\u003c/script>", build.render(result))

    def test_excel(self):
        from openpyxl import Workbook
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            for name, rows in [
                ("families", [["3K", False, "falsely (2)", 2]]),
                ("levels", [["beam", "noun", "A1", "Light", "Ray", ""],
                            ["beam", "noun", "B1", "", "", "Structure"]])
            ]:
                book = Workbook()
                book.active.title = "ALL_sep"
                book.active.append(["column"] * len(rows[0]))
                for row in rows:
                    book.active.append(row)
                book.save(p / (name + ".xlsx"))
                book.close()
            fam, ce, _ = resources.resources(p)
            self.assertIn((3, "false"), fam["falsely"])
            hits = resources.match(ce, "beams", "beam", "NOUN")
            self.assertEqual([r[0] for r in hits], ["A1", "B1"])
            self.assertIn(("Coreinventory2", "Ray", "Light"), list(resources.categories(hits[0])))
            self.assertFalse(resources.match(ce, "beams", "beam", "VERB"))
            (p / "levels.csv").touch()
            with self.assertRaises(ValueError):
                resources.resources(p)


class DemoOnly(unittest.TestCase):
    def test_published_html(self):
        data = build.analyze(build.DEMO)
        self.assertEqual(build.render(data, True).encode(), (ROOT / "demo.html").read_bytes())
        for mode in data["rows"]:
            indices = [i for row in data["rows"][mode] for i in row[6]]
            self.assertEqual(sorted(indices), list(range(len(data["occ"]))))


if __name__ == "__main__":
    unittest.main()
