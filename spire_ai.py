import argparse
import hashlib
import json
from pathlib import Path

MODEL = "Qwen/Qwen3.5-4B"
SYSTEM = 'Choose one legal action. Reply only with JSON: {"action_id": "<id>"}.'

def require(ok, message):
  if not ok: raise ValueError(message)

def split_for(run_id):
  bucket = int(hashlib.sha256(run_id.encode("utf-8")).hexdigest(), 16) % 100
  return "train" if bucket < 80 else "validation" if bucket < 90 else "test"

def validate(ex):
  require(isinstance(ex, dict), "record must be an object")
  require(isinstance(ex.get("run_id"), str) and bool(ex["run_id"].strip()), "run_id must be nonempty")
  require(isinstance(ex.get("state"), dict), "state must be an object")
  actions = ex.get("legal_actions")
  require(isinstance(actions, list) and bool(actions), "legal_actions must be a nonempty list")
  require(all(isinstance(a, dict) and isinstance(a.get("id"), str) and bool(a["id"]) for a in actions), "each action needs a nonempty string id")
  ids = [a["id"] for a in actions]
  require(len(ids) == len(set(ids)), "action ids must be unique")
  require(ex.get("action_id") in ids, "label must be a legal action id")
  return ex

def to_chat(ex):
  ex = validate(ex)
  payload = json.dumps({"state": ex["state"], "legal_actions": ex["legal_actions"]}, ensure_ascii=False, sort_keys=True)
  answer = json.dumps({"action_id": ex["action_id"]}, ensure_ascii=False)
  return {"run_id": ex["run_id"], "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": payload}, {"role": "assistant", "content": answer}]}

def parse_action(response, legal_actions):
  result = json.loads(response)
  require(isinstance(result, dict) and set(result) == {"action_id"}, "response must contain only action_id")
  require(isinstance(result["action_id"], str), "action_id must be a string")
  require(result["action_id"] in [a["id"] for a in legal_actions], "action is not legal")
  return result["action_id"]

def write_split(target, name, rows):
  selected = [to_chat(row) for row in rows if split_for(row["run_id"]) == name]
  content = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in selected)
  (target / (name + ".jsonl")).write_text(content, encoding="utf-8")
  return len(selected)

def prepare(source, destination):
  lines = Path(source).read_text(encoding="utf-8").splitlines()
  rows = [validate(json.loads(line)) for line in lines if line.strip()]
  require(bool(rows), "input is empty")
  target = Path(destination)
  target.mkdir(parents=True, exist_ok=False)
  counts = {name: write_split(target, name, rows) for name in ("train", "validation", "test")}
  print(json.dumps(counts))

def main():
  parser = argparse.ArgumentParser(description="Validate normalized decisions and split by run")
  parser.add_argument("input", help="normalized JSONL; one decision per line")
  parser.add_argument("output", help="new output directory")
  args = parser.parse_args()
  prepare(args.input, args.output)

if __name__ == "__main__": main()
  
