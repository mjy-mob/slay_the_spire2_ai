import json
import tempfile
import unittest
from pathlib import Path
from spire_ai import parse_action, prepare, split_for, to_chat, validate

class PipelineTests(unittest.TestCase):
  def test_pipeline(self):
    row = {"run_id": "run-1", "state": {"hp": 70}, "legal_actions": [{"id": "end"}, {"id": "play"}], "action_id": "end"}
    self.assertEqual(validate(row), row)
    self.assertRaises(ValueError, validate, dict(row, action_id="missing"))
    self.assertRaises(ValueError, validate, dict(row, legal_actions=[{"id": "end"}, {"id": "end"}]))
    self.assertRaises(ValueError, validate, dict(row, run_id=""))
    self.assertEqual(parse_action('{"action_id": "end"}', row["legal_actions"]), "end")
    self.assertRaises(ValueError, parse_action, '{"action_id": "missing"}', row["legal_actions"])
    self.assertRaises(ValueError, parse_action, '{"action_id": "end", "extra": 1}', row["legal_actions"])
    chat = to_chat(row)
    self.assertEqual(json.loads(chat["messages"][-1]["content"]), {"action_id": "end"})
    self.assertEqual(split_for("run-1"), split_for("run-1"))
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    source = root / "input.jsonl"
    rows = [row, dict(row, action_id="play"), dict(row, run_id="run-2")]
    source.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    prepare(source, root / "out")
    parts = {n: [json.loads(line) for line in (root / "out" / (n + ".jsonl")).read_text(encoding="utf-8").splitlines()] for n in ("train", "validation", "test")}
    self.assertEqual(sum(len(p) for p in parts.values()), 3)
    self.assertEqual(sum(any(r["run_id"] == "run-1" for r in p) for p in parts.values()), 1)
    self.assertEqual(sum(r["run_id"] == "run-1" for p in parts.values() for r in p), 2)
    self.assertRaises(FileExistsError, prepare, source, root / "out")
    tmp.cleanup()
if __name__ == "__main__": unittest.main()
  
