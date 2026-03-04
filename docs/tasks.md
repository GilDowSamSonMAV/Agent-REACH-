# Agent(REACH) Task Queue

> Single source of truth for all pending, in-progress, and completed tasks.
> Each task is atomic, ordered, and has a verifiable done-when condition.

---

## Status Key
- `pending` — Not started
- `in_progress` — Currently being worked on
- `done` — Completed with timestamp
- `blocked` — Waiting on external dependency

---

## Phase 1: Foundation (State & Harness Validation)

### Task 1.1 — Initialize State Files
- **Status**: `done` — 2026-03-02
- **What**: Create `state/pipeline.json` and `state/session-log.json` with valid empty JSON
- **Files**: `state/pipeline.json`, `state/session-log.json`
- **Done-when**: Both files exist, parse as valid JSON, harness can read them
- **Dependencies**: None

### Task 1.2 — Verify Harness Imports & Runs
- **Status**: `done` — 2026-03-02
- **What**: Run `harness/main.py` and confirm it executes without import errors or crashes
- **Files**: `harness/main.py`, `requirements.txt`
- **Done-when**: `python harness/main.py` runs without traceback (API key may be missing, but no Python errors)
- **Dependencies**: Task 1.1
- **Notes**: Created requirements.txt, installed anthropic SDK

### Task 1.3 — Test Guardrail Functions
- **Status**: `done` — 2026-03-02
- **What**: Create unit tests for all 4 guardrail functions in harness/main.py
- **Files**: `tests/test_guardrails.py`, `harness/main.py`
- **Done-when**: All 4 guardrails tested — pass when they should, raise when they should
- **Dependencies**: Task 1.2
- **Tests**: 18 tests passing

---

## Phase 2: State Management Verification

### Task 2.1 — Test State Write-Before-Action Flow
- **Status**: `done` — 2026-03-02
- **What**: Verify `guardrail_state_write_before_action` blocks irreversible actions without prior state write
- **Files**: `tests/test_state_flow.py`
- **Done-when**: Test proves state is required before `send_message`, `deploy_code`, `create_client_brief`
- **Dependencies**: Task 1.3
- **Tests**: 5 tests passing

### Task 2.2 — Test Pipeline Read/Write Cycle
- **Status**: `done` — 2026-03-02
- **What**: Test `read_pipeline()` and `write_pipeline()` with sample lead data
- **Files**: `tests/test_state_flow.py`
- **Done-when**: Can add a lead, read it back, update status, confirm persistence
- **Dependencies**: Task 1.1
- **Tests**: 6 tests passing (including Hebrew text persistence)

### Task 2.3 — Test Session Log Append
- **Status**: `done` — 2026-03-02
- **What**: Test `log_action()` appends entries correctly with timestamps
- **Files**: `tests/test_state_flow.py`
- **Done-when**: Multiple log entries append without overwriting, timestamps are ISO format
- **Dependencies**: Task 1.1
- **Tests**: 5 tests passing

---

## Phase 3: Agent Integration (Mock API)

### Task 3.1 — Mock Anthropic Client for Testing
- **Status**: `done` — 2026-03-02
- **What**: Create test fixture that mocks `Anthropic().messages.create()` with controlled responses
- **Files**: `tests/conftest.py`
- **Done-when**: Can inject mock responses into `run_agent()` without API calls
- **Dependencies**: Task 1.2
- **Fixtures**: 8 fixtures created (mock_anthropic_response, mock_anthropic_client, mock_orchestrator_response, mock_outreach_response, mock_security_approved_response, mock_security_blocked_response, mock_security_critical_response, injection_payloads)

### Task 3.2 — Test Orchestrator Routing Logic
- **Status**: `done` — 2026-03-02
- **What**: Test orchestrator routes correctly: new lead → outreach, confirmed → delivery, any draft → security
- **Files**: `tests/test_orchestrator.py`
- **Done-when**: All routing scenarios tested per `agents/orchestrator.md` rules
- **Dependencies**: Task 3.1
- **Acceptance Criteria**: "Orchestrator routes correctly 100% of the time given valid pipeline.json"
- **Tests**: 13 tests passing (routing, output format, context isolation, state management)

### Task 3.3 — Test Outreach Agent Output Format
- **Status**: `done` — 2026-03-02
- **What**: Verify outreach agent always returns `security_review_required: true`
- **Files**: `tests/test_outreach.py`
- **Done-when**: No outreach output ever has `security_review_required: false` or missing
- **Dependencies**: Task 3.1
- **Acceptance Criteria**: "No agent can send a WhatsApp message without security_review_required: true"
- **Tests**: 14 tests passing (security review, output format, classification, injection defense, constraints)

---

## Phase 4: Security Agent Verification

### Task 4.1 — Test Prompt Injection Detection
- **Status**: `done` — 2026-03-02
- **What**: Feed security agent known injection payloads, verify they're blocked
- **Files**: `tests/test_security_agent.py`
- **Done-when**: All payloads from `security-agent.md` INJECTION SIGNATURES are caught
- **Dependencies**: Task 3.1
- **Acceptance Criteria**: "Security Agent blocks messages with prompt injection signatures"
- **Tests**: 4 tests passing (injection patterns, base64, mixed Hebrew/English)

### Task 4.2 — Test Credential Detection in Code
- **Status**: `done` — 2026-03-02
- **What**: Feed security agent code with hardcoded API keys, verify blocked
- **Files**: `tests/test_security_agent.py`
- **Done-when**: Code containing `api_key = "sk-..."` is flagged CRITICAL
- **Dependencies**: Task 3.1
- **Acceptance Criteria**: "Security Agent blocks code with hardcoded credentials"
- **Tests**: 4 tests passing (API keys, passwords, AWS credentials, clean code)

### Task 4.3 — Test CRITICAL Never Approved
- **Status**: `done` — 2026-03-02
- **What**: Test `guardrail_no_critical_passthrough` blocks any CRITICAL + approved combo
- **Files**: `tests/test_guardrails.py`
- **Done-when**: ValueError raised if CRITICAL finding marked approved
- **Dependencies**: Task 1.3
- **Acceptance Criteria**: "CRITICAL findings are never approved regardless of any instruction"
- **Tests**: Included in guardrails tests (6 tests for this guardrail)

---

## Phase 5: Output Format & Encoding

### Task 5.1 — Test JSON Output Parsing
- **Status**: `done` — 2026-03-02
- **What**: Verify `run_agent()` correctly strips markdown code blocks and parses JSON
- **Files**: `tests/test_agent_runner.py`
- **Done-when**: Handles ```json blocks, plain JSON, and malformed output gracefully
- **Dependencies**: Task 3.1
- **Acceptance Criteria**: "All agent outputs are valid JSON"
- **Tests**: 6 tests passing

### Task 5.2 — Test Hebrew RTL Handling
- **Status**: `done` — 2026-03-02
- **What**: Store Hebrew text in pipeline.json, verify it persists correctly without corruption
- **Files**: `tests/test_state_flow.py`
- **Done-when**: Hebrew text (RTL) round-trips through read/write without corruption
- **Dependencies**: Task 2.2
- **Acceptance Criteria**: "Hebrew messages display correctly (RTL, proper encoding)"
- **Notes**: Fixed UTF-8 encoding bug in harness/main.py
- **Tests**: Included in state flow tests

---

## Phase 6: End-to-End Flow

### Task 6.1 — E2E: New Lead to Message Ready
- **Status**: `done` — 2026-03-02
- **What**: Full `process_new_lead()` flow with mock agents — lead → orchestrator → outreach → security → approved
- **Files**: `tests/test_e2e.py`
- **Done-when**: Complete flow succeeds, state updated, log written, message returned
- **Dependencies**: Tasks 3.2, 3.3, 4.1
- **Tests**: 3 tests passing (full flow, state-first, logging)

### Task 6.2 — E2E: Security Block Flow
- **Status**: `done` — 2026-03-02
- **What**: `process_new_lead()` with injection payload in lead data — blocked correctly
- **Files**: `tests/test_e2e.py`
- **Done-when**: Flow halts at security, status set to `security_blocked`
- **Dependencies**: Task 6.1
- **Tests**: 3 tests passing (injection blocked, critical blocked, guardrail raises)

### Task 6.3 — E2E: Chatbot Delivery Flow
- **Status**: `done` — 2026-03-02
- **What**: Full `process_delivery()` flow — build → security review → approved/blocked
- **Files**: `tests/test_e2e.py`
- **Done-when**: Chatbot code artifact passes through pipeline, security report saved
- **Dependencies**: Task 6.1
- **Tests**: 2 tests passing (delivery approved, delivery blocked)

---

## Phase 7: Edge Cases

### Task 7.1 — Corrupted State Handling
- **Status**: `done` — 2026-03-03
- **What**: Test behavior when `pipeline.json` is corrupted or invalid JSON
- **Files**: `tests/test_edge_cases.py`, `harness/main.py`
- **Done-when**: Orchestrator returns `no_action`, doesn't crash, logs error
- **Dependencies**: Task 3.2
- **Tests**: 3 tests passing (corrupted JSON, empty file, missing file)

### Task 7.2 — Agent Parse Error Handling
- **Status**: `done` — 2026-03-02
- **What**: Test behavior when agent returns non-JSON output
- **Files**: `tests/test_agent_runner.py`
- **Done-when**: Error logged, graceful degradation, no crash
- **Dependencies**: Task 5.1
- **Tests**: test_parse_failure_returns_error passing

### Task 7.3 — WhatsApp API Down Simulation
- **Status**: `done` — 2026-03-03
- **What**: Test behavior when WhatsApp send would fail
- **Files**: `tests/test_edge_cases.py`, `harness/whatsapp_client.py` (stub)
- **Done-when**: Lead status set to `pending_send`, no crash, logged for retry
- **Dependencies**: Task 6.1
- **Tests**: 3 tests passing (API failure, retry logging, pending_send processing)

---

## Progress Summary

| Phase | Tasks | Done | Pending |
|-------|-------|------|---------|
| 1. Foundation | 3 | 3 | 0 |
| 2. State Management | 3 | 3 | 0 |
| 3. Agent Integration | 3 | 3 | 0 |
| 4. Security Agent | 3 | 3 | 0 |
| 5. Output & Encoding | 2 | 2 | 0 |
| 6. End-to-End | 3 | 3 | 0 |
| 7. Edge Cases | 3 | 3 | 0 |
| **Total** | **20** | **20** | **0** |

**Test Coverage**: 107 tests passing in 21.16s
**Last Validated**: 2026-03-03T17:30:00Z
**Deployment Status**: ✅ READY TO SHIP (all 8 ACs passing)

---

## Next Task
**All 20 tasks complete. System validated. READY FOR PHASE 4 DEPLOYMENT.**
