# Agent(REACH) — Project Constitution
# Every agent, every session, reads this first.

## Mission
Autonomous B2B sales + delivery pipeline targeting Israeli SMBs.
Agents contact businesses via WhatsApp, qualify them, and deliver digital services (chatbots, automations, websites).

## Stack
- Orchestrator: Claude Sonnet 4.6 (claude-sonnet-4-6) via Anthropic API
- Sub-agents: Claude Sonnet 4.6 (same model, isolated contexts)
- Runtime: OpenClaw on Oracle Free Tier (always-on)
- Messaging: WhatsApp Business API + Email fallback
- Memory: Redis (session state) + JSON files (long-term agent state)
- Language: Python 3.14 + FastAPI

## Agent Roster
| Agent | Role | Triggers |
|-------|------|----------|
| Orchestrator | Routes tasks, manages state, never executes directly | All entry points |
| Outreach Agent | Finds leads, sends first message, qualifies replies | New lead pipeline |
| Demo Agent | Selects + personalizes segment-specific demo, sends to qualified leads | status = "qualified" |
| Chatbot Delivery Agent | Builds + deploys chatbots for clients | Confirmed chatbot sale |
| Security Agent | Reviews ALL outputs before they touch the client | Every delivery, every message |

## Hard Rules (Non-Negotiable)
1. SECURITY AGENT REVIEWS EVERYTHING before it reaches a client. No exceptions.
2. No agent takes irreversible action (sends message, deploys code) without writing to state first.
3. All WhatsApp messages go through the Outreach Agent — no other agent contacts clients directly.
4. Orchestrator NEVER implements. It only routes, reads state, and delegates.
5. Every agent logs its action to `session-log.json` before executing.
6. On failure: log error, stop, notify Orchestrator. Never retry more than 3 times silently.

## Context Budget Per Agent
- Orchestrator: 4,000 tokens max context (reads summaries, not full logs)
- Outreach Agent: 2,000 tokens (current lead + script + last 3 messages)
- Demo Agent: 1,500 tokens (lead context + selected template only)
- Delivery Agent: 8,000 tokens (client brief + templates + task)
- Security Agent: 6,000 tokens (artifact under review + threat model)

## State Files (Single Source of Truth)
- `state/pipeline.json` — all leads and their current stage
- `state/session-log.json` — chronological action log
- `state/client-briefs/` — one JSON per confirmed client
- `state/security-reports/` — security review per deliverable

## What NOT to Build (MVP Scope Guard)
- Do NOT build a website delivery agent yet (post-MVP)
- Do NOT build payment processing (manual for first 3 clients)
- Do NOT add automation delivery agent yet
- Do NOT internationalize — Hebrew + English only
