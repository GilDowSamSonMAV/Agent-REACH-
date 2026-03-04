"""
Test suite for state management functions.
Tasks 2.1, 2.2, 2.3 — State write-before-action, pipeline read/write, session log append.
"""

import json
import pytest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from harness.main import (
    read_pipeline,
    write_pipeline,
    log_action,
    guardrail_state_write_before_action,
)


class TestPipelineReadWrite:
    """Test pipeline read/write cycle (Task 2.2)."""

    def test_read_empty_pipeline(self, patched_state_dir):
        """Reading empty pipeline returns default structure."""
        pipeline = read_pipeline()
        assert "leads" in pipeline
        assert isinstance(pipeline["leads"], list)

    def test_write_and_read_pipeline(self, patched_state_dir, sample_lead):
        """Write pipeline and read it back."""
        pipeline = {"leads": [sample_lead]}
        write_pipeline(pipeline)

        result = read_pipeline()
        assert len(result["leads"]) == 1
        assert result["leads"][0]["id"] == sample_lead["id"]
        assert result["leads"][0]["business_name"] == sample_lead["business_name"]

    def test_update_lead_status(self, patched_state_dir, sample_lead):
        """Update lead status and verify persistence."""
        # Initial write
        pipeline = {"leads": [sample_lead]}
        write_pipeline(pipeline)

        # Update status
        pipeline = read_pipeline()
        pipeline["leads"][0]["status"] = "contacted"
        write_pipeline(pipeline)

        # Verify
        result = read_pipeline()
        assert result["leads"][0]["status"] == "contacted"

    def test_multiple_leads(self, patched_state_dir, sample_lead):
        """Handle multiple leads correctly."""
        lead2 = sample_lead.copy()
        lead2["id"] = "test-lead-002"
        lead2["business_name"] = "מסעדת דוד"

        pipeline = {"leads": [sample_lead, lead2]}
        write_pipeline(pipeline)

        result = read_pipeline()
        assert len(result["leads"]) == 2
        assert result["leads"][0]["id"] == "test-lead-001"
        assert result["leads"][1]["id"] == "test-lead-002"

    def test_hebrew_text_persistence(self, patched_state_dir):
        """Hebrew text persists correctly (RTL encoding)."""
        hebrew_lead = {
            "id": "hebrew-test",
            "business_name": "מספרה רונית בתל אביב",
            "notes": "לקוח מעוניין בצ'אטבוט לקביעת תורים"
        }

        pipeline = {"leads": [hebrew_lead]}
        write_pipeline(pipeline)

        result = read_pipeline()
        assert result["leads"][0]["business_name"] == "מספרה רונית בתל אביב"
        assert result["leads"][0]["notes"] == "לקוח מעוניין בצ'אטבוט לקביעת תורים"

    def test_missing_pipeline_file(self, patched_state_dir):
        """Handle missing pipeline.json gracefully."""
        # Remove the file
        (patched_state_dir / "pipeline.json").unlink()

        # Should return default structure
        result = read_pipeline()
        assert result == {"leads": []}


class TestSessionLogAppend:
    """Test session log append functionality (Task 2.3)."""

    def test_log_action_appends(self, patched_state_dir):
        """Log entries append without overwriting."""
        log_action({"action": "first_action"})
        log_action({"action": "second_action"})
        log_action({"action": "third_action"})

        log_path = patched_state_dir / "session-log.json"
        logs = json.loads(log_path.read_text(encoding="utf-8"))

        assert len(logs) == 3
        assert logs[0]["action"] == "first_action"
        assert logs[1]["action"] == "second_action"
        assert logs[2]["action"] == "third_action"

    def test_log_action_has_timestamp(self, patched_state_dir):
        """Log entries include ISO timestamp."""
        log_action({"action": "test_action"})

        log_path = patched_state_dir / "session-log.json"
        logs = json.loads(log_path.read_text(encoding="utf-8"))

        assert "timestamp" in logs[0]
        # Verify ISO format (basic check)
        timestamp = logs[0]["timestamp"]
        assert "T" in timestamp  # ISO format has T separator
        # Should parse without error
        datetime.fromisoformat(timestamp)

    def test_log_preserves_existing_entries(self, patched_state_dir):
        """New log entries don't overwrite existing ones."""
        # Pre-populate log
        log_path = patched_state_dir / "session-log.json"
        existing = [{"timestamp": "2026-01-01T00:00:00", "action": "existing"}]
        log_path.write_text(json.dumps(existing), encoding="utf-8")

        # Add new entry
        log_action({"action": "new_action"})

        logs = json.loads(log_path.read_text())
        assert len(logs) == 2
        assert logs[0]["action"] == "existing"
        assert logs[1]["action"] == "new_action"

    def test_log_with_complex_data(self, patched_state_dir):
        """Log entries can contain complex nested data."""
        log_action({
            "action": "orchestrator_decision",
            "output": {
                "decision": "route_to_outreach",
                "lead_id": "test-001",
                "context": {"business_type": "barbershop"}
            }
        })

        log_path = patched_state_dir / "session-log.json"
        logs = json.loads(log_path.read_text(encoding="utf-8"))

        assert logs[0]["output"]["decision"] == "route_to_outreach"
        assert logs[0]["output"]["context"]["business_type"] == "barbershop"

    def test_log_hebrew_content(self, patched_state_dir):
        """Log entries with Hebrew content persist correctly."""
        log_action({
            "action": "message_drafted",
            "content": "שלום! ראיתי את העסק שלכם"
        })

        log_path = patched_state_dir / "session-log.json"
        logs = json.loads(log_path.read_text(encoding="utf-8"))

        assert logs[0]["content"] == "שלום! ראיתי את העסק שלכם"


class TestStateWriteBeforeAction:
    """Test state-first discipline (Task 2.1)."""

    def test_send_message_requires_state(self):
        """send_message requires state write first."""
        with pytest.raises(ValueError) as exc_info:
            guardrail_state_write_before_action("send_message", state_written=False)
        assert "must write state before send_message" in str(exc_info.value)

    def test_deploy_code_requires_state(self):
        """deploy_code requires state write first."""
        with pytest.raises(ValueError) as exc_info:
            guardrail_state_write_before_action("deploy_code", state_written=False)
        assert "must write state before deploy_code" in str(exc_info.value)

    def test_create_client_brief_requires_state(self):
        """create_client_brief requires state write first."""
        with pytest.raises(ValueError) as exc_info:
            guardrail_state_write_before_action("create_client_brief", state_written=False)
        assert "must write state before create_client_brief" in str(exc_info.value)

    def test_state_written_allows_irreversible(self):
        """All irreversible actions pass when state is written."""
        # These should not raise
        guardrail_state_write_before_action("send_message", state_written=True)
        guardrail_state_write_before_action("deploy_code", state_written=True)
        guardrail_state_write_before_action("create_client_brief", state_written=True)

    def test_reversible_actions_dont_require_state(self):
        """Reversible actions don't require state write."""
        # These should not raise even without state
        guardrail_state_write_before_action("read_data", state_written=False)
        guardrail_state_write_before_action("draft_message", state_written=False)
        guardrail_state_write_before_action("analyze", state_written=False)


class TestStatePipelineIntegration:
    """Integration tests for state management."""

    def test_full_lead_lifecycle(self, patched_state_dir, sample_lead):
        """Full lead lifecycle: add, update, complete."""
        # Add lead
        pipeline = {"leads": [sample_lead]}
        write_pipeline(pipeline)
        log_action({"action": "lead_added", "lead_id": sample_lead["id"]})

        # Update to contacted
        pipeline = read_pipeline()
        pipeline["leads"][0]["status"] = "contacted"
        write_pipeline(pipeline)
        log_action({"action": "status_updated", "lead_id": sample_lead["id"], "new_status": "contacted"})

        # Update to replied
        pipeline = read_pipeline()
        pipeline["leads"][0]["status"] = "replied"
        pipeline["leads"][0]["last_message"] = "כן, מעוניין!"
        write_pipeline(pipeline)
        log_action({"action": "reply_received", "lead_id": sample_lead["id"]})

        # Verify final state
        final_pipeline = read_pipeline()
        assert final_pipeline["leads"][0]["status"] == "replied"
        assert final_pipeline["leads"][0]["last_message"] == "כן, מעוניין!"

        # Verify log
        log_path = patched_state_dir / "session-log.json"
        logs = json.loads(log_path.read_text(encoding="utf-8"))
        assert len(logs) == 3
        assert logs[0]["action"] == "lead_added"
        assert logs[1]["action"] == "status_updated"
        assert logs[2]["action"] == "reply_received"
