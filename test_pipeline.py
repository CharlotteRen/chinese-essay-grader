import json
import unittest
from pipeline import ROOT, run, rubric
from evaluate import metrics
from unittest.mock import patch
from pipeline import LAYERS


def setUpModule():
    global source
    ids = [f"{prefix}{i:02}" for prefix,n in (("C",6),("S",12),("E",12),("Cv",4)) for i in range(1,n+1)]
    source = patch("pipeline.rows",return_value=[
        dict(hifts_id=k,definition=k,hifts_core=str(int(i<20))) for i,k in enumerate(ids)])
    source.start()


def tearDownModule():
    source.stop()


def fake_responses():
    return dict(
        diagnose=dict(theme="T",map=[dict(p=1,role="R",link="L")],
                      evidence={key:dict(p=1,quote="A",impact="I",action="B") for key in LAYERS}),
        score=dict(traits=dict.fromkeys(rubric(),7),overall=8,p=1,quote="A",reason="R",feedback="F"),
        review=dict(specific=True,valid=True,helpful=True,approved=True,issues=[]))


class TestScoring(unittest.TestCase):
    def setUp(self):
        self.doc = dict(text="A书包")
        self.answers = fake_responses()
        self.call = lambda stage,system,data:self.answers[stage]

    def test_replay(self):
        self.assertEqual(run(self.doc,self.call)["overall"],8)
        self.assertEqual(run(self.doc,self.call,direct=True)["status"],"unreviewed")

    def test_hold(self):
        self.answers["review"]["valid"] = False
        self.assertIsNone(run(self.doc,self.call)["overall"])

    def test_invalid(self):
        self.answers["score"]["traits"]["C02"] = 11
        with self.assertRaises(ValueError):
            run(self.doc,self.call)

    def test_quote(self):
        self.answers["score"]["p"] = 2
        with self.assertRaises(ValueError):
            run(self.doc,self.call)

    def test_no_leak(self):
        result = run(dict(self.doc, overall=9))
        self.assertIsNone(result["overall"])
        for task in result["tasks"]:
            self.assertNotIn("overall",task["data"]["essay"])

    def test_full(self):
        self.assertEqual(len(rubric(True)),34)
        self.answers["score"]["traits"] = dict.fromkeys(rubric(True),7)
        with self.assertRaises(ValueError):
            run(self.doc,self.call,full=True)
        self.answers["score"]["traits"]["Cv04"] = None
        self.assertEqual(run(self.doc,self.call,full=True)["overall"],8)

    def test_qwk(self):
        self.assertEqual(metrics([1,3],[1,3])["qwk"],1)
        self.assertEqual(metrics([1,3],[3,1])["qwk"],-1)

class RawOcrTest(unittest.TestCase):
    def test_low_confidence_keeps_text_and_score(self):
        import grade
        import tempfile
        from unittest.mock import patch
        from pathlib import Path
        doc = dict(text="A书包")
        doc["text"] = doc["text"].replace("书包","书苞")
        doc["lines"] = [{"review":True}]
        responses = fake_responses()
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"in.json", Path(tmp)/"out.json"
            src.write_text(json.dumps(doc))
            with patch("sys.argv",["grade.py",str(src),"-o",str(dst)]),patch.object(grade,"Qwen") as model:
                model.return_value.usage = {}
                model.return_value.side_effect = lambda stage,system,data: responses[stage]
                grade.main()
                for req in model.return_value.call_args_list:
                    self.assertIn("书苞",req.kwargs["data"]["essay"]["paragraphs"][0]["text"])
                    self.assertNotIn("lines",req.kwargs["data"]["essay"])
            report=json.loads(dst.read_text())
            self.assertEqual(report["ocr_flags"],[0])
            self.assertEqual(report["model_score"],8)
            self.assertEqual(report["overall"],8)
