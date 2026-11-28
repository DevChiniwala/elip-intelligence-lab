"""HTTP-only canonical smoke test. Resets the synthetic demo tenant at the supplied base URL."""
import argparse
import json
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
from uuid import uuid4

parser = argparse.ArgumentParser()
parser.add_argument("--base-url", default="http://127.0.0.1:3000")
args = parser.parse_args()
base = args.base_url.rstrip("/") + "/api/v1"


def call(path, data=None):
    request = Request(base + path, data=json.dumps(data).encode() if data is not None else None, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


for attempt in range(30):
    try:
        state = call("/demo")
        break
    except (URLError, ConnectionError, TimeoutError):
        if attempt == 29:
            raise
        time.sleep(2)
assert state["demo_mode"], "Smoke test only runs against synthetic demo mode."
assert call("/demo/canonical", {})["loaded"]
message = call("/conversations/messages", {"text": "I am open to remote or Bengaluru roles."})
preview = call("/matches/preview", {"changes": message["preferences"], "expected_revision": 1})
assert preview["summary"]["newly_eligible"] > 0
assert call("/preferences")["revision"] == 1
assert call(f"/matches/preview/{preview['id']}/commit", {})["revision"] == 2
matches = call("/matches/search", {})
saved = {a["job_id"] for a in call("/applications")["applications"]}
match = next(row for row in matches["results"] if row["job"]["id"] not in saved)
application = call("/applications", {"job_id": match["job"]["id"], "match_result_id": match["match_result_id"]})
for stage in ["preparing", "applied", "interviewing"]:
    application = call(f"/applications/{application['id']}/transition", {"new_status": stage, "expected_version": application["version"], "idempotency_key": str(uuid4())})
suggestion = next(s for s in call("/feedback/suggestions")["suggestions"] if s["status"] == "pending")
feedback_preview = call("/matches/preview", {"changes": [suggestion["proposal"]], "expected_revision": 2, "suggestion_id": suggestion["id"]})
assert feedback_preview["summary"]["reranked"] > 0
assert call(f"/feedback/suggestions/{suggestion['id']}/confirm", {"preview_id": feedback_preview["id"]})["revision"] == 3
evaluation = call("/evaluations/run", {})
assert all(evaluation["reliability_probes"].values())
assert all(row["hard_constraint_violation_rate"] == 0 for row in evaluation["systems"][1:])
assert call("/insights")["confirmed_preference_changes"] == 1
assert call("/data/export")["applications"]
print(json.dumps({"smoke": "passed", "corpus_size": state["corpus_size"], "newly_eligible": preview["summary"]["newly_eligible"], "evaluation_id": evaluation["id"], "retrieval_backend": matches["retrieval_backend"]}))
