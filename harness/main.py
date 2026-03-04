"""
Agent(REACH) Harness — Main Orchestration Layer
Wires all agents together. Manages state. Enforces guardrails deterministically.
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from anthropic import Anthropic
from typing import Literal

# ─── CONFIG ────────────────────────────────────────────────────────────────────

MODEL = "claude-sonnet-4-6"
STATE_DIR = Path("state")
AGENTS_DIR = Path("agents")

# Context budgets (tokens) per agent — enforced by harness, not model
CONTEXT_BUDGETS = {
    "orchestrator": 4000,
    "outreach": 2000,
    "security": 6000,
    "delivery": 8000,
}

# ─── STATE MANAGEMENT ──────────────────────────────────────────────────────────

def read_pipeline() -> dict:
    path = STATE_DIR / "pipeline.json"
    if not path.exists():
        return {"leads": []}

    try:
        content = path.read_text(encoding="utf-8")
        if not content.strip():
            # Empty file - return default
            return {"leads": []}
        return json.loads(content)
    except json.JSONDecodeError as e:
        # Corrupted JSON - log error and return default
        log_action({
            "error": "pipeline_corrupted",
            "details": f"Invalid JSON in pipeline.json: {str(e)[:200]}",
            "recovery": "returned_default_empty_leads"
        })
        return {"leads": []}

def write_pipeline(data: dict):
    STATE_DIR.mkdir(exist_ok=True)
    (STATE_DIR / "pipeline.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
    )

def log_action(entry: dict):
    path = STATE_DIR / "session-log.json"
    logs = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    logs.append({"timestamp": datetime.now(timezone.utc).isoformat(), **entry})
    path.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")

# ─── COST TRACKING ─────────────────────────────────────────────────────────────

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

def load_agent_prompt(agent_name: str) -> str:
    path = AGENTS_DIR / f"{agent_name}.md"
    return path.read_text(encoding="utf-8")

# ─── HARNESS GUARDRAILS (deterministic — not LLM) ─────────────────────────────

def guardrail_no_direct_client_contact(agent_name: str, output: dict) -> bool:
    """Block any agent other than outreach from sending messages"""
    if agent_name != "outreach-agent" and output.get("action") == "send_message":
        raise PermissionError(f"GUARDRAIL VIOLATED: {agent_name} attempted direct client contact")
    return True

def guardrail_security_gate(artifact: dict) -> bool:
    """Ensure security_review_required is always True on deliverables"""
    if "security_review_required" in artifact:
        if artifact["security_review_required"] is False:
            raise ValueError("GUARDRAIL VIOLATED: security_review_required cannot be False")
    return True

def guardrail_no_critical_passthrough(security_output: dict) -> bool:
    """Block CRITICAL findings from ever being approved"""
    if security_output.get("risk_level") == "CRITICAL" and security_output.get("approved"):
        raise ValueError("GUARDRAIL VIOLATED: CRITICAL finding cannot be approved")
    return True

def guardrail_state_write_before_action(action_type: str, state_written: bool):
    """Ensure state is written before any irreversible action"""
    irreversible = ["send_message", "deploy_code", "create_client_brief"]
    if action_type in irreversible and not state_written:
        raise ValueError(f"GUARDRAIL VIOLATED: must write state before {action_type}")

# ─── AGENT RUNNER ──────────────────────────────────────────────────────────────

client = Anthropic()

def run_agent(agent_name: str, user_message: str, context: dict = None) -> dict:
    """
    Run a single agent with isolated context.
    Returns parsed JSON output from agent.
    """
    system_prompt = load_agent_prompt(agent_name)

    # ISOLATE: each agent only gets its relevant context slice
    context_str = ""
    if context:
        context_str = f"\n\n<current_context>\n{json.dumps(context, ensure_ascii=False, indent=2)}\n</current_context>"

    # COMPRESS: inject pipeline summary, not full history
    pipeline = read_pipeline()
    pipeline_summary = {
        "total_leads": len(pipeline.get("leads", [])),
        "by_status": {}
    }
    for lead in pipeline.get("leads", []):
        s = lead.get("status", "unknown")
        pipeline_summary["by_status"][s] = pipeline_summary["by_status"].get(s, 0) + 1

    pipeline_str = f"\n\n<pipeline_summary>\n{json.dumps(pipeline_summary, ensure_ascii=False)}\n</pipeline_summary>"

    full_message = user_message + context_str + pipeline_str

    response = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        system=system_prompt,
        messages=[{"role": "user", "content": full_message}]
    )

    # Track usage
    if hasattr(response, 'usage') and hasattr(response.usage, 'input_tokens'):
        try:
            # Extract token counts (handle both real responses and mocks)
            input_tokens = int(response.usage.input_tokens) if not isinstance(response.usage.input_tokens, type(None)) else 0
            output_tokens = int(response.usage.output_tokens) if not isinstance(response.usage.output_tokens, type(None)) else 0
            if input_tokens > 0 or output_tokens > 0:  # Only log if real values (not mocks)
                log_usage(agent_name, input_tokens, output_tokens)
        except (TypeError, ValueError):
            # Mock object or invalid value - skip logging in tests
            pass

    raw = response.content[0].text

    # Parse JSON output
    try:
        # Strip markdown code blocks if present
        if "```json" in raw:
            raw = raw.split("```json")[1].split("```")[0].strip()
        elif "```" in raw:
            raw = raw.split("```")[1].split("```")[0].strip()
        return json.loads(raw)
    except json.JSONDecodeError:
        log_action({"error": "agent_output_parse_failed", "agent": agent_name, "raw_output": raw[:500]})
        return {"error": "parse_failed", "raw": raw[:500]}

# ─── MAIN PIPELINE FLOW ────────────────────────────────────────────────────────

def process_new_lead(lead_data: dict) -> dict:
    """
    Full pipeline run for a new lead or incoming reply.
    Returns final status.
    """
    budget_guard()
    lead_id = lead_data.get("id", str(uuid.uuid4()))
    lead_data["id"] = lead_id

    # Step 1: Write state BEFORE any action (guardrail)
    pipeline = read_pipeline()
    existing = next((l for l in pipeline["leads"] if l["id"] == lead_id), None)
    if not existing:
        pipeline["leads"].append(lead_data)
    write_pipeline(pipeline)
    log_action({"action": "lead_added", "lead_id": lead_id})

    # Step 2: Orchestrator decides routing
    orch_output = run_agent(
        "orchestrator",
        f"New lead requires processing. Lead ID: {lead_id}",
        context={"lead": lead_data}
    )
    log_action({"action": "orchestrator_decision", "output": orch_output})

    if orch_output.get("decision") == "escalate_human":
        update_lead_status(lead_id, "human_review")
        return {"status": "escalated", "lead_id": lead_id}

    # Step 3: Route to Outreach Agent
    if orch_output.get("decision") == "route_to_outreach":
        outreach_output = run_agent(
            "outreach-agent",
            f"Process lead {lead_id}",
            context=orch_output.get("context_to_pass", {})
        )
        log_action({"action": "outreach_output", "lead_id": lead_id, "output": outreach_output})

        # Guardrail check
        guardrail_no_direct_client_contact("outreach-agent", outreach_output)

        # Step 4: Security review of draft message (MANDATORY GATE)
        if outreach_output.get("security_review_required"):
            guardrail_security_gate(outreach_output)

            security_output = run_agent(
                "security-agent",
                "Review this outbound message draft for safety and compliance.",
                context={
                    "artifact_type": "message",
                    "draft": outreach_output.get("draft"),
                    "lead_id": lead_id
                }
            )
            log_action({"action": "security_review", "lead_id": lead_id, "output": security_output})

            # Guardrail: no critical passthrough
            guardrail_no_critical_passthrough(security_output)

            if not security_output.get("approved"):
                update_lead_status(lead_id, "security_blocked")
                return {"status": "blocked_by_security", "findings": security_output.get("findings")}

            # Step 5: Message approved — ready to send (human/WhatsApp API sends it)
            update_lead_status(lead_id, outreach_output.get("status_update", "contacted"))
            return {
                "status": "message_ready",
                "lead_id": lead_id,
                "approved_message": security_output.get("approved_artifact"),
                "whatsapp": lead_data.get("whatsapp")
            }

    return {"status": "no_action", "lead_id": lead_id}


def process_delivery(client_id: str, client_brief: dict) -> dict:
    """
    Build and review a chatbot for a confirmed client.
    """
    budget_guard()
    log_action({"action": "delivery_started", "client_id": client_id})

    # Step 1: Delivery agent builds
    delivery_output = run_agent(
        "chatbot-delivery-agent",
        f"Build chatbot for client {client_id}",
        context=client_brief
    )
    log_action({"action": "delivery_built", "client_id": client_id})

    # Guardrail
    guardrail_security_gate(delivery_output)

    # Step 2: Security reviews code (MANDATORY)
    security_output = run_agent(
        "security-agent",
        "Full security review: code vulnerabilities, prompt injection scan, compliance check, pentest simulation.",
        context={
            "artifact_type": "code",
            "artifact": delivery_output,
            "client_id": client_id
        }
    )

    guardrail_no_critical_passthrough(security_output)

    # Save security report
    report_path = STATE_DIR / "security-reports" / f"{client_id}.json"
    report_path.parent.mkdir(exist_ok=True)
    report_path.write_text(
        json.dumps(security_output, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    if not security_output.get("approved"):
        return {
            "status": "delivery_blocked",
            "risk_level": security_output.get("risk_level"),
            "required_changes": security_output.get("required_changes")
        }

    update_lead_status(client_id, "delivered")
    return {"status": "delivery_approved", "client_id": client_id}


def update_lead_status(lead_id: str, new_status: str):
    pipeline = read_pipeline()
    for lead in pipeline["leads"]:
        if lead["id"] == lead_id:
            lead["status"] = new_status
            lead["last_action"] = datetime.now(timezone.utc).isoformat()
    write_pipeline(pipeline)
    log_action({"action": "status_updated", "lead_id": lead_id, "new_status": new_status})


# ─── ENTRY POINT ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Example: process a new lead
    result = process_new_lead({
        "business_name": "מספרה רונית",
        "business_type": "barbershop",
        "whatsapp": "+972501234567",
        "status": "new",
        "service_interest": "unknown"
    })
    print(json.dumps(result, indent=2, ensure_ascii=False))
