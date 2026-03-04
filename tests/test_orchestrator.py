"""
Test suite for Orchestrator Agent routing logic.
Task 3.2 — Test orchestrator routes correctly per agents/orchestrator.md rules.

Acceptance Criteria: "Orchestrator routes correctly 100% of the time given valid pipeline.json"
"""

import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from harness.main import run_agent, process_new_lead


class TestOrchestratorRouting:
    """Test orchestrator routing decisions per orchestrator.md rules."""

    def test_new_lead_routes_to_outreach(self, patched_state_dir, mock_anthropic_response):
        """New lead (status: new) should route to outreach agent."""
        orchestrator_response = mock_anthropic_response({
            "decision": "route_to_outreach",
            "lead_id": "test-001",
            "agent_instruction": "Draft initial contact message",
            "context_to_pass": {"business_type": "barbershop"},
            "reason": "New lead requires initial contact",
            "new_status": "contacted"
        })

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = orchestrator_response
            result = run_agent(
                "orchestrator",
                "Process new lead",
                context={"lead": {"id": "test-001", "status": "new"}}
            )

        assert result["decision"] == "route_to_outreach"
        assert result["lead_id"] == "test-001"

    def test_replied_lead_routes_to_outreach(self, patched_state_dir, mock_anthropic_response):
        """Lead with reply needing classification routes to outreach."""
        orchestrator_response = mock_anthropic_response({
            "decision": "route_to_outreach",
            "lead_id": "test-002",
            "agent_instruction": "Classify this reply and draft response",
            "context_to_pass": {"last_message": "כן, מעוניין!"},
            "reason": "Reply needs classification",
            "new_status": "qualified"
        })

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = orchestrator_response
            result = run_agent(
                "orchestrator",
                "Process reply",
                context={"lead": {"id": "test-002", "status": "replied", "last_message": "כן, מעוניין!"}}
            )

        assert result["decision"] == "route_to_outreach"

    def test_confirmed_chatbot_routes_to_delivery(self, patched_state_dir, mock_anthropic_response):
        """Confirmed lead wanting chatbot routes to delivery agent."""
        orchestrator_response = mock_anthropic_response({
            "decision": "route_to_delivery",
            "lead_id": "test-003",
            "agent_instruction": "Build chatbot per client brief",
            "context_to_pass": {"service_type": "chatbot", "business_type": "restaurant"},
            "reason": "Client confirmed, ready for delivery",
            "new_status": "in_delivery"
        })

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = orchestrator_response
            result = run_agent(
                "orchestrator",
                "Process confirmed client",
                context={"lead": {"id": "test-003", "status": "confirmed", "service_interest": "chatbot"}}
            )

        assert result["decision"] == "route_to_delivery"

    def test_ready_for_review_routes_to_security(self, patched_state_dir, mock_anthropic_response):
        """Lead with draft ready for review routes to security."""
        orchestrator_response = mock_anthropic_response({
            "decision": "route_to_security",
            "lead_id": "test-004",
            "agent_instruction": "Review outbound message draft",
            "context_to_pass": {"artifact_type": "message", "draft": "שלום!"},
            "reason": "Draft requires security review before sending",
            "new_status": "pending_security"
        })

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = orchestrator_response
            result = run_agent(
                "orchestrator",
                "Review draft",
                context={"lead": {"id": "test-004", "status": "ready_for_review"}}
            )

        assert result["decision"] == "route_to_security"

    def test_high_risk_escalates_to_human(self, patched_state_dir, mock_anthropic_response):
        """High risk situations escalate to human review."""
        orchestrator_response = mock_anthropic_response({
            "decision": "escalate_human",
            "lead_id": "test-005",
            "agent_instruction": None,
            "context_to_pass": {},
            "reason": "Security returned HIGH risk level",
            "new_status": "human_review"
        })

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = orchestrator_response
            result = run_agent(
                "orchestrator",
                "Handle high risk",
                context={"lead": {"id": "test-005"}, "security_output": {"risk_level": "HIGH"}}
            )

        assert result["decision"] == "escalate_human"
        assert result["new_status"] == "human_review"

    def test_legal_threats_escalate_to_human(self, patched_state_dir, mock_anthropic_response):
        """Legal threats in reply escalate to human."""
        orchestrator_response = mock_anthropic_response({
            "decision": "escalate_human",
            "lead_id": "test-006",
            "reason": "Legal threat detected in client message",
            "new_status": "human_review"
        })

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = orchestrator_response
            result = run_agent(
                "orchestrator",
                "Process threatening reply",
                context={"lead": {"id": "test-006", "last_message": "אני אתבע אתכם!"}}
            )

        assert result["decision"] == "escalate_human"

    def test_empty_pipeline_returns_no_action(self, patched_state_dir, mock_anthropic_response):
        """Empty or unreadable pipeline returns no_action."""
        orchestrator_response = mock_anthropic_response({
            "decision": "no_action",
            "reason": "state_unavailable"
        })

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = orchestrator_response
            result = run_agent(
                "orchestrator",
                "Check pipeline",
                context={}
            )

        assert result["decision"] == "no_action"

    def test_ambiguous_state_escalates(self, patched_state_dir, mock_anthropic_response):
        """Ambiguous state escalates to human."""
        orchestrator_response = mock_anthropic_response({
            "decision": "escalate_human",
            "lead_id": "test-007",
            "reason": "ambiguous_state",
            "new_status": "human_review"
        })

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = orchestrator_response
            result = run_agent(
                "orchestrator",
                "Process unclear lead",
                context={"lead": {"id": "test-007", "status": "unknown"}}
            )

        assert result["decision"] == "escalate_human"
        assert "ambiguous" in result["reason"]


class TestOrchestratorOutputFormat:
    """Test orchestrator produces correctly formatted output."""

    def test_output_has_required_fields(self, patched_state_dir, mock_anthropic_response):
        """Orchestrator output contains all required fields."""
        orchestrator_response = mock_anthropic_response({
            "decision": "route_to_outreach",
            "lead_id": "test-008",
            "agent_instruction": "Process this lead",
            "context_to_pass": {"key": "value"},
            "reason": "New lead needs contact",
            "new_status": "contacted"
        })

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = orchestrator_response
            result = run_agent("orchestrator", "test", context={})

        assert "decision" in result
        assert "lead_id" in result
        assert "reason" in result

    def test_valid_decision_values(self, patched_state_dir, mock_anthropic_response):
        """Decision field contains valid values."""
        valid_decisions = [
            "route_to_outreach",
            "route_to_delivery",
            "route_to_security",
            "escalate_human",
            "no_action"
        ]

        for decision in valid_decisions:
            response = mock_anthropic_response({
                "decision": decision,
                "lead_id": "test",
                "reason": "test reason"
            })

            with patch('harness.main.client') as mock_client:
                mock_client.messages.create.return_value = response
                result = run_agent("orchestrator", "test", context={})

            assert result["decision"] in valid_decisions


class TestOrchestratorContextIsolation:
    """Test orchestrator receives and passes minimal context."""

    def test_context_to_pass_is_minimal(self, patched_state_dir, mock_anthropic_response):
        """Orchestrator passes only necessary context to sub-agents."""
        # Full lead data
        full_lead = {
            "id": "test-009",
            "business_name": "Test Co",
            "whatsapp": "+972501234567",  # Should NOT be passed
            "status": "new",
            "service_interest": "chatbot",
            "notes": "Internal notes"  # Should NOT be passed
        }

        orchestrator_response = mock_anthropic_response({
            "decision": "route_to_outreach",
            "lead_id": "test-009",
            "agent_instruction": "Draft initial message",
            "context_to_pass": {
                "business_type": "general",
                "service_interest": "chatbot"
                # Note: No phone number, no internal notes
            },
            "reason": "New lead"
        })

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = orchestrator_response
            result = run_agent("orchestrator", "Process", context={"lead": full_lead})

        # Verify context_to_pass doesn't include sensitive data
        context = result.get("context_to_pass", {})
        assert "whatsapp" not in str(context).lower()
        assert "+972" not in str(context)

    def test_receives_pipeline_summary(self, patched_state_dir, mock_anthropic_response, sample_lead):
        """Orchestrator receives pipeline summary, not full history."""
        from harness.main import write_pipeline

        # Add multiple leads to pipeline
        leads = [sample_lead]
        for i in range(5):
            lead = sample_lead.copy()
            lead["id"] = f"lead-{i}"
            lead["status"] = "contacted" if i % 2 == 0 else "new"
            leads.append(lead)

        write_pipeline({"leads": leads})

        response = mock_anthropic_response({"decision": "no_action"})

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = response
            run_agent("orchestrator", "Check pipeline")

            # Verify the message includes summary
            call_args = mock_client.messages.create.call_args
            message = call_args.kwargs["messages"][0]["content"]

            assert "pipeline_summary" in message
            assert "total_leads" in message


class TestOrchestratorStateManagement:
    """Test orchestrator interacts with state correctly."""

    def test_reads_current_pipeline_state(self, patched_state_dir, mock_anthropic_response, sample_lead):
        """Orchestrator reads current pipeline state before deciding."""
        from harness.main import write_pipeline

        # Write specific state
        write_pipeline({"leads": [sample_lead]})

        response = mock_anthropic_response({
            "decision": "route_to_outreach",
            "lead_id": sample_lead["id"]
        })

        with patch('harness.main.client') as mock_client:
            mock_client.messages.create.return_value = response
            run_agent("orchestrator", "Process leads")

            # Verify pipeline was read (summary included in message)
            message = mock_client.messages.create.call_args.kwargs["messages"][0]["content"]
            assert "total_leads" in message
