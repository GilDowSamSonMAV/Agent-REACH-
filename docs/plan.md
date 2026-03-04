# Plan: Agent(REACH) MVP Deployment
Based on: docs/requirements.md
Generated: 2026-03-03T17:00:00Z

## Architecture Overview

Agent(REACH) is a multi-agent autonomous B2B sales and chatbot delivery pipeline for Israeli SMBs. The system uses a central orchestrator that routes leads through specialized agents, with a mandatory security review gate on every output.

**4-Agent System**:
1. **Orchestrator** — Routes leads based on status, never implements directly
2. **Outreach Agent** — Drafts Hebrew WhatsApp messages, classifies replies
3. **Security Agent** — Mandatory review gate for all messages and code
4. **Chatbot Delivery Agent** — Builds chatbots from templates for confirmed clients

**Data Flow**:
```
Lead arrives → Write to state → Orchestrator reads/routes →
Outreach drafts message → Security reviews →
Approved message ready to send → State updated
```

**Key Design Principles**:
- State-first: All state writes happen BEFORE irreversible actions
- Isolated contexts: Each agent receives only its relevant data slice
- Deterministic guardrails: Harness enforces rules programmatically (not via LLM)
- Security-by-default: No output bypasses the security gate

## Component Map

```
harness\main.py          → Routes leads through agent pipeline, enforces guardrails
agents\orchestrator.md   → System prompt for routing decisions (read-only)
agents\outreach-agent.md → System prompt for Hebrew message drafting (read-only)
agents\security-agent.md → System prompt for security reviews (read-only)
agents\chatbot-delivery-agent.md → System prompt for chatbot building (read-only)
state\pipeline.json      → Persistent lead state (source of truth)
state\session-log.json   → Audit trail of all agent actions
state\usage-log.json     → Token usage and cost tracking ($3.00 daily limit)
tests\                   → 98 tests covering all acceptance criteria
```

## Implementation Steps (mapped to ACs)

### Step 1: Environment Verification
**Satisfies**: AC-7 (valid JSON), Infrastructure prerequisite
- Verify Python 3.x installed and working
- Verify `anthropic` package installed
- Verify `harness\main.py` compiles without errors
- Verify ANTHROPIC_API_KEY environment variable set
- **Done-when**: `python -c "import anthropic; print('OK')"` succeeds

### Step 2: State Initialization
**Satisfies**: AC-6 (state written before action)
- Verify `state\pipeline.json` exists and is valid JSON
- Verify `state\session-log.json` exists and is valid JSON
- Verify schema: pipeline.json contains `{"leads": [...]}`
- Verify schema: session-log.json is a JSON array
- **Done-when**: Both files exist, parse without error, harness can read/write

### Step 3: Agent Team Verification (Spawn 4 Sub-Agents)
**Satisfies**: AC-1, AC-2, AC-3, AC-4, AC-5 (agent behavior validation)
- Spawn 4 parallel verification agents:
  - **Guardrail Verifier**: Audit all `guardrail_*` functions in harness
  - **Agent Prompt Validator**: Check all agents/*.md for required elements
  - **Harness Execution Tracer**: Trace `process_new_lead()` flow
  - **SDD Spec Compliance Checker**: Verify all ACs are testable
- Write results to `state\verify-*.json` (4 files)
- Check for CRITICAL findings — block if found
- **Done-when**: All 4 verification reports exist, no CRITICAL gaps

### Step 4: Test Lead Injection
**Satisfies**: AC-1, AC-4, AC-6, AC-7, AC-8 (end-to-end validation)
- Add test lead to `state\pipeline.json` (TEST-001)
- Run `python harness\main.py` or call `process_new_lead()`
- Verify orchestrator routes to outreach-agent
- Verify outreach-agent sets `security_review_required: true`
- Verify security-agent reviews and approves/blocks
- Verify Hebrew text persists correctly (UTF-8, RTL)
- Verify all outputs are valid JSON
- Verify state written before message prepared
- **Done-when**: Full pipeline executes, lead status updates, message approved

### Step 5: AC Validation Report
**Satisfies**: ALL ACs (comprehensive pass/fail verification)
- For each of 8 acceptance criteria:
  - Run verification test (from tests/ or manual check)
  - Record PASS or FAIL with evidence
  - Document exact file/line/output that proves result
- Generate `state\validation-report.md` with results table
- Compute coverage percentage
- Determine verdict: READY TO SHIP or NEEDS FIXES
- **Done-when**: Validation report exists, all ACs have PASS/FAIL, verdict is binary

### Step 6: Session Closeout
**Satisfies**: AC-6 (state integrity), Deployment accountability
- Update `state\session-log.json` with session summary
- Update `docs\tasks.md` — mark completed tasks DONE with timestamps
- Output final session report to terminal
- Identify next recommended task (if any FAIL exists)
- **Done-when**: All state files updated, human-readable report displayed

## Existing Code to Reuse

**DO NOT recreate or modify these**:
- ✅ `harness\main.py` — Full harness implementation exists (344 lines)
  - Budget guard with $3.00 daily limit
  - 4 deterministic guardrail functions
  - `process_new_lead()` and `process_delivery()` flows
  - State management (read/write pipeline, session logging)
  - Agent runner with isolated contexts
  - UTF-8 encoding fixes for Windows compatibility

- ✅ `agents\*.md` — 4 complete system prompts
  - Orchestrator routing rules (106 lines)
  - Outreach Hebrew message scripts (135 lines)
  - Security threat model + injection signatures (126 lines)
  - Chatbot delivery templates (46 lines)

- ✅ `tests\*.py` — 98 passing tests
  - 18 guardrail tests
  - 17 state flow tests
  - 8 agent runner tests
  - 10 security agent tests
  - 13 orchestrator tests
  - 14 outreach tests
  - 9 end-to-end tests
  - 6 edge case tests

- ✅ `state\pipeline.json` — 2 leads already present
- ✅ `state\session-log.json` — 24 entries from previous session
- ✅ `state\usage-log.json` — Cost tracking operational

## What NOT to Build

**Deployment scope is verification and validation ONLY. Do NOT:**
- ❌ Add new features beyond requirements.md scope
- ❌ Refactor existing harness code (it works)
- ❌ Modify agent system prompts (agents/*.md are read-only)
- ❌ Implement WhatsApp API integration (simulation mode only for MVP)
- ❌ Create new agents beyond the 4 that exist
- ❌ Add a database (file-based JSON is MVP requirement)
- ❌ Build a UI dashboard (out of scope)
- ❌ Implement payment processing (out of scope)
- ❌ Create automated lead scraping (out of scope)

**Role clarification**: You are a Deployment Orchestrator, not a developer. Your job is to verify, initialize, wire, and validate what exists — not to implement new functionality.

## Risks + Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|-----------|
| ANTHROPIC_API_KEY not set | Medium | Critical (blocks all agent calls) | ✅ Check environment variable in Step 1 — output exact instruction if missing, STOP execution |
| harness\main.py has import errors | Low | Critical (system unusable) | ✅ Run `python -m py_compile harness\main.py` in Step 1 — halt if errors |
| State files corrupted (invalid JSON) | Low | High (no state recovery) | ✅ harness\main.py has try/catch for JSONDecodeError, returns default empty state + logs error |
| Agent output not JSON | Low | Medium (operation fails) | ✅ Harness catches ParseError in `run_agent()`, logs raw output, returns error dict |
| Hebrew text encoding breaks on Windows | Low | High (messages corrupt) | ✅ ALREADY FIXED: harness uses `encoding='utf-8'` on all file reads/writes (line 35, 52, 59) |
| Budget exceeded mid-operation | Low | Medium (costs spiral) | ✅ `budget_guard()` checks before every agent call, raises RuntimeError if over $3.00 |
| Security agent compromised by injection | Very Low | Critical (security bypass) | ✅ Security agent has meta-layer defense in system prompt (lines 102-109 of security-agent.md) |
| CRITICAL finding gets approved | Very Low | Critical (dangerous output shipped) | ✅ `guardrail_no_critical_passthrough()` raises ValueError — cannot be bypassed (harness line 122-124) |
| Test lead uses real phone number | Medium | High (accidental real contact) | ✅ Test lead spec requires phone "+972-50-0000000" (clearly fake) + test_mode: true flag |
| Previous session state conflicts | Low | Medium (wrong assumptions) | ✅ Phase 0 INTAKE reads all state files, outputs current status before any action |

## Definition of Done

**READY TO SHIP verdict requires**:
1. ✅ All 8 ACs in requirements.md produce **PASS** in validation report
2. ✅ `state\validation-report.md` exists with evidence for each AC
3. ✅ No CRITICAL findings from any verification sub-agent
4. ✅ Test lead (TEST-001) successfully processed end-to-end
5. ✅ Hebrew message approved by security agent
6. ✅ `state\session-log.json` has complete audit trail of deployment session
7. ✅ `docs\tasks.md` shows all tasks marked DONE with timestamps
8. ✅ Budget spent < $3.00 (verified in usage-log.json)

**Deployment is NOT done until**:
- Validation report shows 100% AC pass rate
- Final session report output to terminal
- Human receives clear next-action instruction (even if "none — system ready")

## Next Steps After This Plan

1. Advance to **Phase 3 — TASKS** (verify docs\tasks.md or generate fresh decomposition)
2. Execute **Phase 4 — EXECUTE** (run tasks in dependency order)
3. Generate **Phase 5 — VALIDATE** (produce validation-report.md)
4. Complete **Phase 6 — SESSION CLOSEOUT** (update all state files, final report)
