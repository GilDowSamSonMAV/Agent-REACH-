# Skill: Token Cost Tracking

Rules for tracking Anthropic API spend in Agent(REACH):

- Always extract usage from API response object — never estimate
- Cost formula: input_tokens * (3/1_000_000) + output_tokens * (15/1_000_000)
- Model: claude-sonnet-4-5 (check MODEL constant in harness/main.py)
- Always append to state/usage-log.json — never overwrite
- Log schema per entry: { timestamp, agent, input_tokens, output_tokens, cost_usd, lead_id }
- Budget guard threshold: $3.00 per session (raise BudgetExceededError before next API call)
- read_usage_summary() must return: { today_usd, total_usd, call_count }
