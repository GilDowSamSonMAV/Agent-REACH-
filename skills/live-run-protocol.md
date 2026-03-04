# Skill: Live Run Protocol

Rules for running Agent(REACH) with real API calls:

- Always check usage-log.json budget BEFORE every API call
- Always run exactly 1 lead per test session — never more
- Always print full agent output: orchestrator decision + draft + security result
- Always verify Hebrew text renders correctly in terminal output
- STOP CONDITIONS (check before every API call):
  - cumulative cost >= $3.00 → raise BudgetExceededError
  - security returns CRITICAL → stop, log, do not continue
  - same lead fails 3 times → set status human_review, stop

- After live run: print cost summary and next recommended action
