# Skill: Edge Case Testing

Rules for writing edge case tests in Agent(REACH):

- Always test both crash prevention AND graceful degradation
- Always verify the error was written to session-log.json
- Always verify the system returns to a valid state after the error
- Mock external dependencies (filesystem, API, network) using pytest fixtures
- Never test implementation details — only test observable behavior
- Test names must describe the scenario: test_corrupted_pipeline_does_not_crash
- Always include: setup (broken state) → action → assert (system survived + logged it)
