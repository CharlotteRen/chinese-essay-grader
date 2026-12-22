"""用固定响应覆盖浏览器流式协议，不向云端发送测试作文。"""
import json
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from backend.main import app, RUBRIC, STAGES


class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, base_url="http://localhost")
        self.headers = {"x-workbench": "1"}

    def test_local_only(self):
        self.assertEqual(self.client.post("/api/review", json={"text":"甲"}).status_code, 403)
        self.assertEqual(len(self.client.get("/api/prompts").json()), 5)

    @patch("backend.main.model")
    def test_steps(self, create):
        evidence = dict(p=1, quote="甲")
        q = Mock(usage={}, side_effect=[
            dict(overview="概括", alignment="扣题", paragraphs=[dict(**evidence, role="开头", point="主题")]),
            dict(nodes=[dict(**evidence, id="N", type="主张", idea="论点")], edges=[], objection="异议", revision="建议"),
            dict(observations=[dict(**evidence, kind="表达", effect="简洁")], summary="评价"),
            dict(overall="总评", dimensions=dict.fromkeys(RUBRIC,"评"),
                 marks={k:dict(**evidence, level=3, reason="依据") for g in RUBRIC.values() for k in g}, feedback="建议"),
            dict(issues=[]),
        ])
        create.return_value = q
        response = self.client.post("/api/review", headers=self.headers,
                                    json={"text":"甲"})
        events = [json.loads(line) for line in response.iter_lines()]
        self.assertEqual([x["stage"] for x in events if "result" in x], list(STAGES))
        self.assertEqual(events[-1]["report"]["total"], 45)
        self.assertIn("45/60", events[-1]["markdown"])
        from highschool import COMMON, DIR
        for call, name in zip(q.call_args_list, (*STAGES, "05_audit")):
            self.assertTrue(call.args[1].startswith(COMMON + (DIR / (name+".txt")).read_text(encoding="utf8")))
    def test_no_overrides(self):
        response = self.client.post("/api/review", headers=self.headers,
                                    json={"text":"甲","prompts":{"04_marks":"改分"}})
        self.assertEqual(response.status_code, 422)

    @patch("backend.main.model")
    def test_model_error(self, create):
        create.return_value = Mock(side_effect=SystemExit("HTTP 401"))
        response = self.client.post("/api/review", headers=self.headers, json={"text":"甲"})
        self.assertIn("401", json.loads(response.text.splitlines()[-1])["error"])
