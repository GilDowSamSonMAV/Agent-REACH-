"""
Test suite for agent runner and output parsing.
Task 5.1 — Verify run_agent() correctly parses JSON outputs.
"""

import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from harness.main import run_agent


class TestAgentOutputParsing:
    """Test JSON output parsing from agents (Task 5.1)."""

    def test_parse_clean_json(self, patched_state_dir, mock_anthropic_response):
        """Parse clean JSON response."""
        expected = {"decision": "route_to_outreach", "lead_id": "test-001"}
        response = mock_anthropic_response(expected)

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = response
            result = run_agent("orchestrator", "test message")

        assert result["decision"] == "route_to_outreach"
        assert result["lead_id"] == "test-001"

    def test_parse_json_with_markdown_block(self, patched_state_dir):
        """Parse JSON wrapped in markdown code block."""
        raw_response = '''Here's my analysis:

```json
{
  "decision": "route_to_security",
  "lead_id": "test-002",
  "reason": "Draft needs review"
}
```

This is the recommended action.'''

        mock_response = MagicMock()
        mock_response.content = [MagicMock()]
        mock_response.content[0].text = raw_response

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = mock_response
            result = run_agent("orchestrator", "test message")

        assert result["decision"] == "route_to_security"
        assert result["lead_id"] == "test-002"

    def test_parse_json_with_generic_code_block(self, patched_state_dir):
        """Parse JSON wrapped in generic code block (no language tag)."""
        raw_response = '''```
{
  "action": "draft_message",
  "draft": "Hello!",
  "security_review_required": true
}
```'''

        mock_response = MagicMock()
        mock_response.content = [MagicMock()]
        mock_response.content[0].text = raw_response

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = mock_response
            result = run_agent("outreach-agent", "test message")

        assert result["action"] == "draft_message"
        assert result["security_review_required"] is True

    def test_parse_failure_returns_error(self, patched_state_dir):
        """Malformed output returns error dict."""
        raw_response = "This is not valid JSON at all, just plain text response."

        mock_response = MagicMock()
        mock_response.content = [MagicMock()]
        mock_response.content[0].text = raw_response

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = mock_response
            result = run_agent("orchestrator", "test message")

        assert "error" in result
        assert result["error"] == "parse_failed"
        assert "raw" in result

    def test_parse_hebrew_json(self, patched_state_dir, mock_anthropic_response):
        """Parse JSON containing Hebrew text."""
        expected = {
            "action": "draft_message",
            "draft": "שלום! ראיתי את העסק שלכם ויש לי רעיון מעולה",
            "lead_id": "hebrew-test",
            "security_review_required": True
        }
        response = mock_anthropic_response(expected)

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = response
            result = run_agent("outreach-agent", "test message")

        assert result["draft"] == "שלום! ראיתי את העסק שלכם ויש לי רעיון מעולה"

    def test_parse_nested_json(self, patched_state_dir, mock_anthropic_response):
        """Parse JSON with nested structures."""
        expected = {
            "decision": "route_to_outreach",
            "context_to_pass": {
                "business_name": "Test Co",
                "details": {
                    "type": "barbershop",
                    "location": "Tel Aviv"
                }
            },
            "findings": [
                {"severity": "LOW", "description": "Minor issue"}
            ]
        }
        response = mock_anthropic_response(expected)

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = response
            result = run_agent("orchestrator", "test message")

        assert result["context_to_pass"]["details"]["type"] == "barbershop"
        assert result["findings"][0]["severity"] == "LOW"


class TestAgentContextIsolation:
    """Test that agents receive isolated context."""

    def test_context_passed_to_agent(self, patched_state_dir, mock_anthropic_response):
        """Context is passed to agent in message."""
        response = mock_anthropic_response({"result": "ok"})

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = response

            run_agent(
                "orchestrator",
                "Process this lead",
                context={"lead_id": "test-123", "business_type": "restaurant"}
            )

            # Verify context was included in the call
            call_args = mock_client.messages.create.call_args
            messages = call_args.kwargs["messages"]
            message_content = messages[0]["content"]

            assert "test-123" in message_content
            assert "restaurant" in message_content

    def test_pipeline_summary_included(self, patched_state_dir, mock_anthropic_response, sample_lead):
        """Pipeline summary is included in agent calls."""
        # Add a lead to pipeline
        from harness.main import write_pipeline
        write_pipeline({"leads": [sample_lead]})

        response = mock_anthropic_response({"result": "ok"})

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = response

            run_agent("orchestrator", "Check pipeline")

            call_args = mock_client.messages.create.call_args
            messages = call_args.kwargs["messages"]
            message_content = messages[0]["content"]

            # Should include pipeline summary
            assert "pipeline_summary" in message_content
            assert "total_leads" in message_content
