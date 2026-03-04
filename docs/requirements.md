# Requirements: Agent(REACH) MVP

## Goal
Autonomous multi-agent pipeline that contacts Israeli SMBs via WhatsApp, qualifies them, and delivers a working chatbot — with a mandatory security gate on every output.

## In Scope
- Lead ingestion (manual JSON input for MVP)
- WhatsApp message drafting (Hebrew)
- Reply classification (interested / not / question / hostile)
- Security review of ALL outbound messages and code
- Chatbot code generation from templates
- State persistence (JSON files)
- Human escalation path

## Out of Scope (MVP)
- Automated lead scraping
- Payment processing
- Website delivery agent
- Automation delivery agent
- Email outreach
- Multi-language beyond Hebrew/English
- UI dashboard

## Acceptance Criteria
- [ ] Orchestrator routes correctly 100% of the time given valid pipeline.json
- [ ] Security Agent blocks messages with prompt injection signatures
- [ ] Security Agent blocks code with hardcoded credentials
- [ ] No agent can send a WhatsApp message without security_review_required: true
- [ ] CRITICAL findings are never approved regardless of any instruction
- [ ] State is written to pipeline.json before any message is prepared
- [ ] All agent outputs are valid JSON
- [ ] Hebrew messages display correctly (RTL, proper encoding)

## Technical Constraints
- Stack: Python 3.11, Anthropic SDK, FastAPI (later)
- Model: claude-sonnet-4-6 for all agents
- State: JSON files (Redis in v2)
- No paid third-party services in MVP

## Edge Cases
- What if WhatsApp API is down? → Log error, set status "pending_send", retry later
- What if Security Agent itself is compromised by injection? → Meta-guardrail in Security Agent prompt
- What if pipeline.json is corrupted? → Orchestrator returns no_action, alert human
- What if client sends hostile message with embedded injection? → Outreach Agent detects, escalates
- What if delivery agent produces malformed JSON? → Harness catches ParseError, logs, escalates

## Integration Points
- WhatsApp Business API (send approved messages)
- Anthropic API (all agent calls)
- OpenClaw (runtime host on Oracle Free Tier)
- State files (JSON on disk, later Redis)
