# Skill: WhatsApp Integration

Rules for WhatsApp Business API integration in Agent(REACH):

- All public functions return dict — never raise exceptions to caller
- On any failure: return { "success": False, "error": "description" }
- Never log full API tokens — mask as "sk-...XXXX" (last 4 chars only)
- Never store message content longer than 500 chars in any log
- Always encode Hebrew text as UTF-8 explicitly
- Always mock HTTP in tests — zero real API calls in test suite
- Health check must complete in under 2 seconds
- On API down: return success=False and set lead status to "pending_send" (not "failed")
- Retry logic: max 3 attempts with 5s backoff before marking pending_send
