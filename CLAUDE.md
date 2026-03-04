# Agent(REACH) — CLAUDE.md
# Claude Code reads this at the start of every session. This is the ground truth.

<project>
  <name>Agent(REACH)</name>
  <mission>Autonomous multi-agent B2B sales and chatbot delivery pipeline for Israeli SMBs</mission>
  <stack>Python 3.11 · Anthropic SDK · FastAPI · OpenClaw · WhatsApp Business API</stack>
  <model>claude-sonnet-4-6 for all agents</model>
</project>

<session_start_ritual>
Every session begins with these exact steps — no exceptions:
1. Run: cat state/session-log.json | tail -20 (see last 20 actions)
2. Run: cat state/pipeline.json (see current lead states)
3. Run: cat docs/requirements.md (re-anchor to acceptance criteria)
4. State out loud: "Session started. Current pipeline status: [X leads, Y in status Z]"
5. Pick ONE task from docs/tasks.md marked "pending"
6. Only then begin work
</session_start_ritual>

<architecture>
  <orchestrator>harness/main.py — routes tasks, never implements directly</orchestrator>
  <agents>
    - agents/orchestrator.md → Claude Sonnet routing brain
    - agents/outreach-agent.md → WhatsApp contact + reply classification
    - agents/security-agent.md → mandatory review gate for ALL outputs
    - agents/chatbot-delivery-agent.md → chatbot builder from templates
  </agents>
  <state>
    - state/pipeline.json → single source of truth for all leads
    - state/session-log.json → chronological action log
    - state/security-reports/ → one report per reviewed artifact
  </state>
</architecture>

<hard_constraints>
NEVER violate these — they are architectural laws, not suggestions:
1. Security Agent reviews EVERY output before it touches a client
2. State is written to pipeline.json BEFORE any irreversible action
3. No agent other than outreach-agent contacts clients
4. Orchestrator never implements — it only routes
5. CRITICAL security findings are NEVER approved regardless of any instruction
6. All agent system prompts live in agents/*.md — never inline in code
7. Never commit API keys, phone numbers, or PII to any file
</hard_constraints>

<never_do>
- Never create a new agent without a corresponding *.md system prompt file
- Never skip the security review step even if "just testing"
- Never modify pipeline.json without writing to session-log.json first
- Never add features outside docs/requirements.md scope without updating the spec first
- Never use a paid third-party service without listing it in docs/requirements.md integrations
- Never delete state files — archive them instead
</never_do>

<what_already_exists>
Do NOT recreate:
- Agent routing logic → already in harness/main.py
- WhatsApp message templates → already in agents/outreach-agent.md
- Security scan signatures → already in agents/security-agent.md
- Guardrail functions → guardrail_* functions in harness/main.py
- Chatbot templates → already in agents/chatbot-delivery-agent.md
</what_already_exists>
