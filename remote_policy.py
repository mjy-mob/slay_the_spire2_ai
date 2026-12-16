import json
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from spire_ai import MODEL, SYSTEM, parse_action, require, validate

class NoRedirect(HTTPRedirectHandler):
  def redirect_request(self, req, fp, code, msg, headers, newurl):
    return None

def choose_action(state, legal_actions, endpoint, api_key=None, model=MODEL, timeout=60):
  parts = urlsplit(endpoint)
  require(parts.scheme == "https" and bool(parts.netloc), "HTTPS endpoint required")
  require(isinstance(legal_actions, list) and bool(legal_actions), "legal_actions must be nonempty")
  require(isinstance(legal_actions[0], dict) and isinstance(legal_actions[0].get("id"), str), "action needs an id")
  validate({"run_id": "live", "state": state, "legal_actions": legal_actions, "action_id": legal_actions[0]["id"]})
  payload = json.dumps({"state": state, "legal_actions": legal_actions}, ensure_ascii=False, sort_keys=True)
  messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": payload}]
  data = json.dumps({"model": model, "messages": messages, "temperature": 0, "max_tokens": 128}).encode("utf-8")
  headers = {"Content-Type": "application/json"}
  headers.update({"Authorization": "Bearer " + api_key} if api_key else {})
  request = Request(endpoint, data=data, headers=headers, method="POST")
  with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
    body = json.load(response)
  return parse_action(body["choices"][0]["message"]["content"], legal_actions)
