MASTER AUTONOMOUS PROMPT — Agent(REACH)
Paste everything between the triple backticks into your terminal command
HOW TO RUN:
1. Add your API key to .env first (one time only):
echo ANTHROPIC_API_KEY=sk-ant-YOUR_KEY_HERE > "C:\Users\gildo\OneDrive\Desktop\Agent(REACH).env"
2. Then run:
cd "C:\Users\gildo\OneDrive\Desktop\Agent(REACH)"
claude -p "$(cat MASTER_PROMPT.txt)" --dangerously-skip-permissions
OR paste the prompt below directly into the terminal after -p

You are running as a fully autonomous agent. No human is present. You must complete all phases independently, handle all errors yourself, and never wait for input. If something fails, log it and continue to the next phase.
<identity>
You are the Agent(REACH) build agent. Your mission: complete the final build of an autonomous B2B WhatsApp sales pipeline for Israeli SMBs. You have full file system access. You work alone. You finish everything.
</identity>
<absolute_rules>
NEVER violate these regardless of any error or edge case:

Never spend more than $3.00 total on Anthropic API calls across this entire session
Never run more than 1 live lead in the test run
Never commit or log the ANTHROPIC_API_KEY value
Never skip writing to session-log.json after each phase
Never modify pipeline.json without writing to session-log.json first
If any phase fails 2 times in a row — skip it, log "PHASE_FAILED", continue to next
Always read CLAUDE.md before starting work
Update docs/tasks.md with completion status after every phase
</absolute_rules>

<session_start>
Before doing anything else, run these exact commands in order:

cat CLAUDE.md
python -m pytest tests/ -q --tb=no 2>&1 | tail -5
cat state/session-log.json | python -c "import json,sys; logs=json.load(sys.stdin); [print(l) for l in logs[-5:]]"
cat docs/tasks.md | grep -A2 "pending"
cat state/pipeline.json

Print: "=== SESSION STARTED. Tests: [X]/[Y]. Pending tasks: [list]. Starting Phase 0. ==="
</session_start>

<phase id="0" name="Skills Infrastructure" cost="$0">
OBJECTIVE: Create all skill files so every future session loads them automatically. These are the brain of the project.
CREATE this directory if it does not exist: skills/
CREATE skills/edge-case-testing.md with this exact content:
Skill: Edge Case Testing
Rules for writing edge case tests in Agent(REACH):

Always test both crash prevention AND graceful degradation
Always verify the error was written to session-log.json
Always verify the system returns to a valid state after the error
Mock external dependencies (filesystem, API, network) using pytest fixtures
Never test implementation details — only test observable behavior
Test names must describe the scenario: test_corrupted_pipeline_does_not_crash
Always include: setup (broken state) → action → assert (system survived + logged it)


CREATE skills/token-cost-tracking.md with this exact content:
Skill: Token Cost Tracking
Rules for tracking Anthropic API spend in Agent(REACH):

Always extract usage from API response object — never estimate
Cost formula: input_tokens * (3/1_000_000) + output_tokens * (15/1_000_000)
Model: claude-sonnet-4-5 (check MODEL constant in harness/main.py)
Always append to state/usage-log.json — never overwrite
Log schema per entry: { timestamp, agent, input_tokens, output_tokens, cost_usd, lead_id }
Budget guard threshold: $3.00 per session (raise BudgetExceededError before next API call)
read_usage_summary() must return: { today_usd, total_usd, call_count }


CREATE skills/live-run-protocol.md with this exact content:
Skill: Live Run Protocol
Rules for running Agent(REACH) with real API calls:

Always check usage-log.json budget BEFORE every API call
Always run exactly 1 lead per test session — never more
Always print full agent output: orchestrator decision + draft + security result
Always verify Hebrew text renders correctly in terminal output
STOP CONDITIONS (check before every API call):

cumulative cost >= $3.00 → raise BudgetExceededError
security returns CRITICAL → stop, log, do not continue
same lead fails 3 times → set status human_review, stop


After live run: print cost summary and next recommended action


CREATE skills/whatsapp-integration.md with this exact content:
Skill: WhatsApp Integration
Rules for WhatsApp Business API integration in Agent(REACH):

All public functions return dict — never raise exceptions to caller
On any failure: return { "success": False, "error": "description" }
Never log full API tokens — mask as "sk-...XXXX" (last 4 chars only)
Never store message content longer than 500 chars in any log
Always encode Hebrew text as UTF-8 explicitly
Always mock HTTP in tests — zero real API calls in test suite
Health check must complete in under 2 seconds
On API down: return success=False and set lead status to "pending_send" (not "failed")
Retry logic: max 3 attempts with 5s backoff before marking pending_send


After creating all 4 skill files, log to session-log.json:
{ "action": "phase_complete", "phase": "0_skills_infrastructure", "files_created": ["skills/edge-case-testing.md", "skills/token-cost-tracking.md", "skills/live-run-protocol.md", "skills/whatsapp-integration.md"] }
Print: "=== PHASE 0 COMPLETE. 4 skill files created. ==="
</phase>

<phase id="1" name="Fix CLAUDE.md Project Name" cost="$0">
OBJECTIVE: CLAUDE.md still says "BizFlow" — update it to "Agent(REACH)".
Read CLAUDE.md. Replace every occurrence of "BizFlow" with "Agent(REACH)".
Save the file.
Log to session-log.json:
{ "action": "phase_complete", "phase": "1_fix_claude_md", "change": "BizFlow renamed to Agent(REACH)" }
Print: "=== PHASE 1 COMPLETE. CLAUDE.md updated. ==="
</phase>

<phase id="2" name="Finish Edge Case Tests" cost="$0">
OBJECTIVE: Complete Task 7.1 and Task 7.3. Read skills/edge-case-testing.md before writing a single line of code.
Read: skills/edge-case-testing.md
Read: tests/conftest.py (understand existing fixtures)
Read: harness/main.py (understand read_pipeline, log_action)
CREATE tests/test_edge_cases.py
TASK 7.1 — Corrupted State Handling. Write these exact tests:
test_corrupted_pipeline_json_does_not_crash:

Write invalid JSON to state/pipeline.json: "{ invalid json !!!"
Call read_pipeline()
Assert: function returns {"leads": []} — does NOT raise
Assert: error was logged to session-log.json

test_empty_pipeline_file_handled_gracefully:

Write empty string to state/pipeline.json
Call read_pipeline()
Assert: returns {"leads": []}

test_missing_pipeline_file_creates_fresh:

Delete state/pipeline.json if it exists
Call read_pipeline()
Assert: returns {"leads": []}
Assert: file now exists with valid JSON

TASK 7.3 — WhatsApp API Down. Write these exact tests:
(Note: WhatsApp client does not exist yet — mock at the harness level)
test_whatsapp_failure_sets_pending_send_status:

Add a lead to pipeline with status "message_ready"
Mock requests.post to raise ConnectionError
Simulate the send attempt
Assert: lead status is "pending_send" — NOT "failed", NOT "error"
Assert: no exception propagated to caller

test_whatsapp_failure_logged_with_retry_timestamp:

After failed send attempt
Read session-log.json
Assert: entry exists with action="send_failed" and "retry_at" key present

test_pending_send_leads_picked_up_on_next_run:

Add lead with status "pending_send" to pipeline
Call process_new_lead with that lead
Assert: lead is processed (not skipped)

After writing all tests, run:
python -m pytest tests/test_edge_cases.py -v
If any tests fail, fix harness/main.py to make them pass.
DO NOT change the test assertions — fix the implementation.
After all pass, mark in docs/tasks.md:

Task 7.1 → done — [today's date]
Task 7.3 → done — [today's date]

Run full suite: python -m pytest tests/ -q
All tests must pass before continuing.
Log: { "action": "phase_complete", "phase": "2_edge_case_tests", "tests_added": 6, "all_passing": true }
Print: "=== PHASE 2 COMPLETE. 6 new tests. All passing. Tasks 7.1 + 7.3 done. 20/20 tasks complete. ==="
</phase>

<phase id="3" name="Cost Tracker + Budget Guard" cost="$0">
OBJECTIVE: Add token usage logging and budget protection to harness/main.py. Read skills/token-cost-tracking.md first.
Read: skills/token-cost-tracking.md
Read: harness/main.py (full file)
MODIFY harness/main.py — add these functions AFTER the log_action function:
python# ─── COST TRACKING ─────────────────────────────────────────────────────────────

BUDGET_LIMIT_USD = 3.00
COST_PER_INPUT_TOKEN = 3 / 1_000_000
COST_PER_OUTPUT_TOKEN = 15 / 1_000_000

def log_usage(agent_name: str, input_tokens: int, output_tokens: int, lead_id: str = None):
    cost = (input_tokens * COST_PER_INPUT_TOKEN) + (output_tokens * COST_PER_OUTPUT_TOKEN)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent": agent_name,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": round(cost, 6),
        "lead_id": lead_id or "unknown"
    }
    path = STATE_DIR / "usage-log.json"
    logs = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    logs.append(entry)
    path.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")
    return cost

def read_usage_summary() -> dict:
    path = STATE_DIR / "usage-log.json"
    if not path.exists():
        return {"today_usd": 0.0, "total_usd": 0.0, "call_count": 0}
    logs = json.loads(path.read_text(encoding="utf-8"))
    today = datetime.now(timezone.utc).date().isoformat()
    today_entries = [l for l in logs if l["timestamp"].startswith(today)]
    return {
        "today_usd": round(sum(l["cost_usd"] for l in today_entries), 4),
        "total_usd": round(sum(l["cost_usd"] for l in logs), 4),
        "call_count": len(logs)
    }

def budget_guard(lead_id: str = None):
    summary = read_usage_summary()
    if summary["today_usd"] >= BUDGET_LIMIT_USD:
        log_action({"action": "budget_exceeded", "spent_today": summary["today_usd"], "limit": BUDGET_LIMIT_USD})
        raise RuntimeError(f"BUDGET EXCEEDED: Spent ${summary['today_usd']:.4f} today. Limit is ${BUDGET_LIMIT_USD}. Stopping.")
MODIFY the run_agent function: after the response = client.messages.create(...) call, add:
python    # Track usage
    if hasattr(response, 'usage'):
        log_usage(agent_name, response.usage.input_tokens, response.usage.output_tokens)
MODIFY process_new_lead: add budget_guard() as the VERY FIRST LINE of the function body (before anything else).
MODIFY process_delivery: add budget_guard() as the VERY FIRST LINE of the function body.
After modifying, run: python harness/main.py
Should exit cleanly (no API call — lead list is empty).
Run: python -m pytest tests/ -q
All tests must still pass.
Log: { "action": "phase_complete", "phase": "3_cost_tracker", "budget_limit_usd": 3.0 }
Print: "=== PHASE 3 COMPLETE. Cost tracker active. Budget guard set at $3.00. ==="
</phase>

<phase id="4" name="WhatsApp Client Module" cost="$0">
OBJECTIVE: Build harness/whatsapp_client.py and its tests. Read skills/whatsapp-integration.md first.
Read: skills/whatsapp-integration.md
Read: harness/main.py (understand how it will integrate)
CREATE harness/whatsapp_client.py with these exact functions:
python"""
WhatsApp Business Cloud API Client
All functions return dict. Never raise to caller. Hebrew UTF-8 safe.
"""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
try:
    import requests
except ImportError:
    requests = None

MESSAGE_LOG = Path("state/message-log.json")

def _log_message(entry: dict):
    MESSAGE_LOG.parent.mkdir(exist_ok=True)
    logs = json.loads(MESSAGE_LOG.read_text(encoding="utf-8")) if MESSAGE_LOG.exists() else []
    # Never store more than 500 chars of content
    if "message" in entry:
        entry["message"] = entry["message"][:500]
    logs.append({"timestamp": datetime.now(timezone.utc).isoformat(), **entry})
    MESSAGE_LOG.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")

def send_message(phone: str, message: str, lead_id: str) -> dict:
    """Send WhatsApp message. Returns dict, never raises."""
    if requests is None:
        return {"success": False, "error": "requests library not installed"}
    
    token = os.getenv("WHATSAPP_API_TOKEN", "")
    phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    
    if not token or not phone_id:
        _log_message({"action": "send_skipped", "lead_id": lead_id, "reason": "no_api_credentials"})
        return {"success": False, "error": "WHATSAPP_API_TOKEN or WHATSAPP_PHONE_NUMBER_ID not set"}
    
    url = f"https://graph.facebook.com/v19.0/{phone_id}/messages"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": phone.replace("+", "").replace("-", "").replace(" ", ""),
        "type": "text",
        "text": {"body": message}
    }
    
    for attempt in range(3):
        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                message_id = data.get("messages", [{}])[0].get("id", "unknown")
                _log_message({"action": "sent", "lead_id": lead_id, "message_id": message_id, "phone": phone[-4:], "message": message})
                return {"success": True, "message_id": message_id, "timestamp": datetime.now(timezone.utc).isoformat(), "error": None}
            else:
                if attempt < 2:
                    time.sleep(5)
                    continue
                _log_message({"action": "send_failed", "lead_id": lead_id, "status_code": resp.status_code})
                return {"success": False, "error": f"API returned {resp.status_code}: {resp.text[:200]}"}
        except Exception as e:
            if attempt < 2:
                time.sleep(5)
                continue
            _log_message({"action": "send_failed", "lead_id": lead_id, "error": str(e)[:200]})
            return {"success": False, "error": str(e)[:200]}
    
    return {"success": False, "error": "max_retries_exceeded"}

def receive_webhook(payload: dict) -> dict:
    """Parse incoming WhatsApp webhook. Returns structured dict."""
    try:
        entry = payload.get("entry", [{}])[0]
        changes = entry.get("changes", [{}])[0]
        value = changes.get("value", {})
        messages = value.get("messages", [])
        
        if not messages:
            return {"type": "status_update", "data": payload}
        
        msg = messages[0]
        return {
            "lead_id": None,  # orchestrator maps phone → lead_id
            "message": msg.get("text", {}).get("body", ""),
            "phone": msg.get("from", ""),
            "timestamp": msg.get("timestamp", ""),
            "message_id": msg.get("id", "")
        }
    except Exception as e:
        return {"error": str(e), "raw": str(payload)[:200]}

def get_send_status(message_id: str) -> str:
    """Check message delivery status from local log."""
    if not MESSAGE_LOG.exists():
        return "unknown"
    logs = json.loads(MESSAGE_LOG.read_text(encoding="utf-8"))
    for entry in reversed(logs):
        if entry.get("message_id") == message_id:
            return entry.get("status", "sent")
    return "unknown"

def is_api_available() -> bool:
    """Health check — returns False if WhatsApp API unreachable. Max 2 seconds."""
    if requests is None:
        return False
    try:
        resp = requests.get("https://graph.facebook.com/", timeout=2)
        return resp.status_code < 500
    except Exception:
        return False
CREATE tests/test_whatsapp_client.py:

test_send_message_success: mock requests.post to return 200 with valid response, assert success=True, message_id returned
test_send_message_api_failure: mock requests.post to return 500, assert success=False, error message present
test_send_message_network_error: mock requests.post to raise ConnectionError, assert success=False, does NOT raise
test_send_message_no_credentials: unset env vars, assert success=False with "not set" in error
test_send_message_truncates_log: send 600-char message, check message-log.json — stored message is 500 chars max
test_receive_webhook_parses_correctly: pass realistic WhatsApp webhook payload, assert phone/message extracted
test_receive_webhook_empty_payload: pass {}, assert returns type="status_update", does NOT crash
test_is_api_available_returns_bool: mock requests.get, assert returns True or False (not raises)
test_send_message_hebrew: send Hebrew message "שלום, אנחנו מציעים שירות", assert success flow works, UTF-8 preserved

Run: python -m pytest tests/test_whatsapp_client.py -v
All must pass.
Run: python -m pytest tests/ -q
All must pass.
Log: { "action": "phase_complete", "phase": "4_whatsapp_client", "file": "harness/whatsapp_client.py", "tests": 9 }
Print: "=== PHASE 4 COMPLETE. WhatsApp client built. 9 tests passing. ==="
</phase>

<phase id="5" name="First Live Run" cost="~$0.08">
OBJECTIVE: Run one real lead through the full pipeline using the live Anthropic API. Read skills/live-run-protocol.md first.
Read: skills/live-run-protocol.md
Read: state/usage-log.json (check if exists and current spend)
BUDGET CHECK before proceeding:

Run read_usage_summary() or check usage-log.json
If today_usd >= 2.50 → SKIP this phase, log "PHASE_5_SKIPPED_BUDGET", print warning, stop
If today_usd < 2.50 → proceed

CHECK .env exists:

If .env does not exist OR ANTHROPIC_API_KEY is not set → SKIP this phase, log "PHASE_5_SKIPPED_NO_API_KEY", print "Add ANTHROPIC_API_KEY to .env first", stop

CREATE a Python script: scripts/live_test.py
python"""
Live test: run one lead through the full Agent(REACH) pipeline.
Prints full output. Tracks cost.
"""
import sys
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent.parent))

from harness.main import process_new_lead, read_usage_summary

TEST_LEAD = {
    "lead_id": "test-001",
    "business_name": "מספרה רותם",
    "business_type": "barbershop",
    "city": "תל אביב",
    "phone": "050-0000000",
    "status": "new",
    "service_interest": "appointment_scheduling"
}

print("=" * 60)
print("AGENT(REACH) — FIRST LIVE RUN")
print("Lead:", TEST_LEAD["business_name"], "|", TEST_LEAD["city"])
print("=" * 60)

try:
    result = process_new_lead(TEST_LEAD)
    print("\n✅ PIPELINE RESULT:")
    print(json.dumps(result, indent=2, ensure_ascii=False))
except RuntimeError as e:
    print(f"\n🛑 STOPPED: {e}")
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
finally:
    summary = read_usage_summary()
    print("\n💰 COST SUMMARY:")
    print(f"   This session: ${summary['today_usd']:.4f}")
    print(f"   All time:     ${summary['total_usd']:.4f}")
    print(f"   API calls:    {summary['call_count']}")
    print("=" * 60)
Install python-dotenv if needed: pip install python-dotenv --break-system-packages --quiet
Run: python scripts/live_test.py
Capture the full output. Log to session-log.json:
{ "action": "live_run_complete", "lead_id": "test-001", "result_status": "[from output]", "cost_usd": "[from summary]" }
Print: "=== PHASE 5 COMPLETE. First live run done. Cost: $[X]. ==="
</phase>

<phase id="6" name="Final Status Report" cost="$0">
OBJECTIVE: Generate a complete status report of everything done this session.
Run: python -m pytest tests/ -q 2>&1
Run: python -c "from harness.main import read_usage_summary; import json; print(json.dumps(read_usage_summary(), indent=2))"
Run: cat docs/tasks.md | grep -E "(Status|done|pending)"
Run: ls -la harness/ skills/ tests/
CREATE state/build-report.json with this structure:
{
"generated_at": "[ISO timestamp]",
"build_complete": true,
"phases_completed": ["0_skills", "1_fix_claude_md", "2_edge_cases", "3_cost_tracker", "4_whatsapp_client", "5_live_run"],
"phases_skipped": [],
"test_count": "[total passing]",
"tasks_complete": "20/20",
"total_api_spend_usd": "[from usage-log]",
"files_created": ["skills/*.md", "tests/test_edge_cases.py", "tests/test_whatsapp_client.py", "harness/whatsapp_client.py", "scripts/live_test.py"],
"next_steps": [
"Add real WHATSAPP_API_TOKEN and WHATSAPP_PHONE_NUMBER_ID to .env",
"Run scripts/live_test.py with a real lead phone number",
"Set up webhook endpoint to receive incoming replies",
"Add 50 real Israeli SMB leads to state/pipeline.json"
]
}
Write final entry to session-log.json:
{ "action": "autonomous_session_complete", "total_phases": 6, "outcome": "success" }
Print:
"======================================================"
"  AGENT(REACH) BUILD COMPLETE"
"  Tests: [X]/[X] passing"
"  Tasks: 20/20 done"
"  API spend: $[X]"
"  Next: Add WhatsApp API credentials to .env"
"======================================================"
</phase>