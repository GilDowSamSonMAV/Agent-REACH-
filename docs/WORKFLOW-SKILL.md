---
name: workflow-orchestration
description: >
  Master skill for end-to-end multi-phase project execution using AI agents.
  Combines SDD (Spec-Driven Development), Context Engineering, Harness Engineering,
  and Agent Team orchestration into a single repeatable workflow loop.
  Trigger when: building or deploying any multi-agent system, running a multi-phase
  project with sub-agents, structuring how Claude Code should execute a complex session,
  or any time you need a repeatable, verifiable execution loop that doesn't drift.
  Works for ANY project type — backend API, AI pipeline, deployment, data engineering, SaaS.
---

# Workflow Orchestration Skill

The complete loop for executing any multi-phase project with AI agents — from intake
to validated delivery, without vibe coding, without scope creep, without context rot.

---

## The Core Insight

Most agent failures are not model failures. They are workflow failures:
- Agent starts building before the spec is clear
- Agent loses context between phases
- No one defines what "done" means, so the agent never stops
- State isn't persisted → agent restarts from scratch each session
- No validation loop → hallucinated "done" gets shipped

This skill fixes all of that.

---

## The 6-Phase Workflow Loop

Every project — no matter how complex — runs through this loop:

```
INTAKE → SPECIFY → PLAN → TASK → EXECUTE → VALIDATE
  ↑                                              ↓
  └──────────── (loop if criteria fail) ─────────┘
```

### Phase 0: INTAKE — Understand Before Acting

Before touching any file or tool, the agent must answer these questions:

```
What is the end state? (fully working = _____)
What is the current state? (what exists, what's missing)
What are the constraints? (OS, stack, money, time, compliance)
What is explicitly OUT of scope? (prevent scope creep)
What is the single most important thing to deliver first?
```

Output: A written intake summary in session-log.json before any action.
Rule: If any intake question cannot be answered from available files → STOP and ask.

---

### Phase 1: SPECIFY — Validate the Spec Exists

Before building, before deploying, before even planning:

```
Check: Does docs/requirements.md exist?
  → YES: Read it. Audit every AC for binary testability.
  → NO: Generate it from project context using SDD template.

For each Acceptance Criterion, ask:
  "Can I write a test that produces PASS or FAIL for this criterion?"
  → YES: Criterion is valid.
  → NO: Criterion is vague → rewrite it or flag for human input.

Output: Spec audit report.
  - Total ACs: [N]
  - Binary-testable: [N]
  - Vague/needs rewrite: [N] → list them
  - Verdict: SPEC VALID | SPEC NEEDS WORK
```

Never proceed to Phase 2 if SPEC NEEDS WORK without human resolution.

---

### Phase 2: PLAN — Decide Before Implementing

Once spec is valid, generate docs/plan.md (if missing):

```
Architecture overview — what components exist, how they connect
Implementation steps — ordered, with clear deliverables
Existing code to reuse — what NOT to reinvent
What NOT to build — explicit out-of-scope list
Risks + mitigations — what could go wrong and the contingency
Definition of Done — maps to ACs from requirements.md
```

Rule: The plan must trace every major AC to at least one implementation step.
If a plan step doesn't trace to an AC → it's scope creep. Remove it.

---

### Phase 3: TASKS — Decompose Into Atomic Units

Generate docs/tasks.md. Every task must have:

```
ID: TASK-NNN
Name: [human-readable name]
Type: new_file | modify | verify | run_command | spawn_agent
What: [precise description — no ambiguity]
Files: [exact paths to create or modify]
Done when: [binary condition — either it is or it isn't]
AC traced: [which AC from requirements.md this satisfies]
Dependencies: [TASK-NNN or NONE]
Do NOT: [common mistake to prevent]
Agent: [which agent/sub-agent handles this]
```

Ordering rules:
1. State writes always come before any action that reads state
2. Verification tasks always come after implementation tasks
3. No task depends on more than 3 others (complexity limit)
4. If a task can't be done in < 15 minutes, break it in half

---

### Phase 4: EXECUTE — Run Tasks With Context Discipline

Execution rules (non-negotiable):

**Context discipline:**
- Each sub-agent receives ONLY its relevant context slice
- Never pass full history to a sub-agent
- State files (JSON) are the communication layer between agents
- Sub-agent writes result → main agent reads result → updates pipeline

**State-first discipline:**
- Write intended action to state BEFORE executing it
- If execution fails, state shows what was attempted
- Session-log.json updated after every significant action

**One-task-per-session rule (for Claude Code):**
- Pick ONE task from docs/tasks.md marked "pending"
- Complete it fully including verification
- Update docs/tasks.md (DONE + timestamp)
- Update session-log.json
- Do NOT start the next task — stop and report

**Agent team spawning pattern:**
```
Main agent identifies parallelizable tasks (no shared state, independent outputs)
↓
Spawns sub-agents with minimal, isolated context
↓
Each sub-agent writes to state/[task-name]-result.json
↓
Main agent reads all result files
↓
Main agent merges results and updates pipeline.json
↓
Main agent logs to session-log.json
```

**Stop conditions — stop and report to human when:**
- Any sub-agent returns CRITICAL finding
- A state file write fails
- A task has been attempted twice with the same failure
- An action would cost real money
- Required external credential is missing
- Two consecutive test failures on same function

---

### Phase 5: VALIDATE — Test Every AC

After all tasks are complete, run through requirements.md and validate each AC:

```
For each AC in requirements.md:
  1. Run the test or check that verifies it
  2. Record: PASS | FAIL
  3. If PASS: link to evidence (log line, file, output)
  4. If FAIL: generate a new TASK-NNN to fix it → loop back to Phase 3
```

Output: Validation report (in session-log.json or separate validation-report.md):

```markdown
## Validation Report
Timestamp: [ISO]

| AC | Criterion | Status | Evidence |
|----|-----------|--------|----------|
| AC-1 | [text] | ✅ PASS | [proof] |
| AC-2 | [text] | ❌ FAIL | [what failed] |

Overall: [N/N] criteria passing
Verdict: READY TO SHIP | NEEDS FIXES
```

Never declare done without a completed validation report.
Verdict is binary: READY TO SHIP or NEEDS FIXES. No middle ground.

---

### Phase 6: CLOSEOUT — Preserve State for Next Session

Every session ends with:

```
1. Update docs/tasks.md
   → Mark completed tasks as DONE with timestamp
   → Mark in-progress tasks back to PENDING if not finished (no partial)
   → List next recommended task (do NOT start it)

2. Update state/session-log.json
   → session_id, started_at, completed_at
   → tasks_completed: [list]
   → tasks_remaining: [list]
   → blockers: [any unresolved issues]
   → next_recommended_task: TASK-NNN — [reason]

3. Git commit (if applicable)
   → Descriptive commit message
   → Include: what was done, what AC it satisfies

4. Final session report (output to human):
   → What was done this session
   → What remains
   → Next action for human (if any)
   → Next recommended task for next session
```

---

## Context Management Rules (Applied Per Phase)

Based on context engineering principles — what goes in the context window and when:

```
Phase 0 (Intake):    READ  → CLAUDE.md, AGENTS.md, session-log.json (last 20 lines)
Phase 1 (Specify):   READ  → docs/requirements.md
Phase 2 (Plan):      READ  → requirements.md, existing code headers (not full files)
Phase 3 (Tasks):     READ  → requirements.md, plan.md
Phase 4 (Execute):   READ  → current task only + files task touches
Phase 5 (Validate):  READ  → requirements.md ACs + test outputs
Phase 6 (Closeout):  WRITE → session-log.json, tasks.md
```

Rule: Never load a file that isn't needed for the current phase.
Rule: Summarize — don't inject full files when a summary suffices.
Rule: State files (pipeline.json, session-log.json) are the memory between phases.

---

## Workflow Quality Checklist

Before declaring any phase complete:

Phase 1 (Specify):
- [ ] Every AC is binary testable (PASS/FAIL)
- [ ] Out of scope section exists and is specific
- [ ] Edge cases documented

Phase 2 (Plan):
- [ ] Every major AC maps to a plan step
- [ ] "Do not build" list exists
- [ ] Existing code to reuse is identified

Phase 3 (Tasks):
- [ ] Every task has a binary "done when" condition
- [ ] Every task traces to at least one AC
- [ ] No task depends on more than 3 others

Phase 4 (Execute):
- [ ] State written before action
- [ ] Session-log updated after every significant action
- [ ] Sub-agents received isolated context only

Phase 5 (Validate):
- [ ] Every AC has a validation result (PASS/FAIL)
- [ ] Evidence provided for every PASS
- [ ] New tasks created for every FAIL

Phase 6 (Closeout):
- [ ] tasks.md updated with DONE timestamps
- [ ] session-log.json updated with full session summary
- [ ] Next session's entry point is clear

---

## Anti-Patterns This Workflow Prevents

| Anti-Pattern | How This Workflow Prevents It |
|---|---|
| Vibe coding | Phase 1 forces binary ACs before any code |
| Scope creep | Plan phase has explicit "do not build" list |
| Context rot | State files are the memory, not context window |
| Hallucinated "done" | Phase 5 validation requires evidence, not self-assessment |
| Lost between sessions | Phase 6 closeout preserves full state |
| Sub-agent pollution | Execute phase enforces context isolation |
| Implicit decisions | Plan phase requires written architectural decisions |
| Moving goalposts | Spec is locked before execution begins |

---

## The One Rule

**If you don't know what done looks like before you start, you'll never know when to stop.**

Write the acceptance criteria first. Always.
