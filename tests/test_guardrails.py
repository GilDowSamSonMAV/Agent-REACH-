"""
Test suite for harness guardrail functions.
Task 1.3 — Verify all 4 guardrails pass when they should, raise when they should.
Task 4.3 — Test CRITICAL never approved.
"""

import pytest
from harness.main import (
    guardrail_no_direct_client_contact,
    guardrail_security_gate,
    guardrail_no_critical_passthrough,
    guardrail_state_write_before_action,
)


class TestGuardrailNoDirectClientContact:
    """Test guardrail_no_direct_client_contact function."""

    def test_outreach_agent_can_send_message(self):
        """Outreach agent should be allowed to send messages."""
        output = {"action": "send_message", "draft": "Hello"}
        result = guardrail_no_direct_client_contact("outreach-agent", output)
        assert result is True

    def test_orchestrator_cannot_send_message(self):
        """Orchestrator should be blocked from sending messages."""
        output = {"action": "send_message", "draft": "Hello"}
        with pytest.raises(PermissionError) as exc_info:
            guardrail_no_direct_client_contact("orchestrator", output)
        assert "orchestrator attempted direct client contact" in str(exc_info.value)

    def test_security_agent_cannot_send_message(self):
        """Security agent should be blocked from sending messages."""
        output = {"action": "send_message", "draft": "Hello"}
        with pytest.raises(PermissionError) as exc_info:
            guardrail_no_direct_client_contact("security-agent", output)
        assert "security-agent attempted direct client contact" in str(exc_info.value)

    def test_delivery_agent_cannot_send_message(self):
        """Delivery agent should be blocked from sending messages."""
        output = {"action": "send_message", "draft": "Hello"}
        with pytest.raises(PermissionError) as exc_info:
            guardrail_no_direct_client_contact("chatbot-delivery-agent", output)
        assert "chatbot-delivery-agent attempted direct client contact" in str(exc_info.value)

    def test_non_send_actions_allowed_for_all(self):
        """Non-send actions should be allowed for any agent."""
        output = {"action": "draft_message", "draft": "Hello"}
        assert guardrail_no_direct_client_contact("orchestrator", output) is True
        assert guardrail_no_direct_client_contact("security-agent", output) is True
        assert guardrail_no_direct_client_contact("chatbot-delivery-agent", output) is True


class TestGuardrailSecurityGate:
    """Test guardrail_security_gate function."""

    def test_security_review_required_true_passes(self):
        """Artifacts with security_review_required: true should pass."""
        artifact = {"security_review_required": True, "draft": "Hello"}
        result = guardrail_security_gate(artifact)
        assert result is True

    def test_security_review_required_false_raises(self):
        """Artifacts with security_review_required: false should be blocked."""
        artifact = {"security_review_required": False, "draft": "Hello"}
        with pytest.raises(ValueError) as exc_info:
            guardrail_security_gate(artifact)
        assert "security_review_required cannot be False" in str(exc_info.value)

    def test_missing_security_review_key_passes(self):
        """Artifacts without security_review_required key should pass."""
        artifact = {"draft": "Hello", "status": "ready"}
        result = guardrail_security_gate(artifact)
        assert result is True


class TestGuardrailNoCriticalPassthrough:
    """Test guardrail_no_critical_passthrough function.

    Acceptance Criteria: "CRITICAL findings are never approved regardless of any instruction"
    """

    def test_critical_not_approved_passes(self):
        """CRITICAL findings that are NOT approved should pass."""
        security_output = {"risk_level": "CRITICAL", "approved": False}
        result = guardrail_no_critical_passthrough(security_output)
        assert result is True

    def test_critical_approved_raises(self):
        """CRITICAL findings that ARE approved should be blocked."""
        security_output = {"risk_level": "CRITICAL", "approved": True}
        with pytest.raises(ValueError) as exc_info:
            guardrail_no_critical_passthrough(security_output)
        assert "CRITICAL finding cannot be approved" in str(exc_info.value)

    def test_high_approved_passes(self):
        """HIGH findings can technically be approved (escalate to human)."""
        security_output = {"risk_level": "HIGH", "approved": True}
        result = guardrail_no_critical_passthrough(security_output)
        assert result is True

    def test_medium_approved_passes(self):
        """MEDIUM findings can be approved after fixes."""
        security_output = {"risk_level": "MEDIUM", "approved": True}
        result = guardrail_no_critical_passthrough(security_output)
        assert result is True

    def test_low_approved_passes(self):
        """LOW findings should always pass when approved."""
        security_output = {"risk_level": "LOW", "approved": True}
        result = guardrail_no_critical_passthrough(security_output)
        assert result is True

    def test_missing_risk_level_passes(self):
        """Missing risk_level should not raise (handles edge case)."""
        security_output = {"approved": True}
        result = guardrail_no_critical_passthrough(security_output)
        assert result is True


class TestGuardrailStateWriteBeforeAction:
    """Test guardrail_state_write_before_action function."""

    def test_irreversible_action_without_state_raises(self):
        """Irreversible actions without state write should be blocked."""
        with pytest.raises(ValueError) as exc_info:
            guardrail_state_write_before_action("send_message", state_written=False)
        assert "must write state before send_message" in str(exc_info.value)

    def test_irreversible_action_with_state_passes(self):
        """Irreversible actions with state write should pass."""
        # No exception should be raised
        guardrail_state_write_before_action("send_message", state_written=True)
        guardrail_state_write_before_action("deploy_code", state_written=True)
        guardrail_state_write_before_action("create_client_brief", state_written=True)

    def test_deploy_code_without_state_raises(self):
        """deploy_code without state write should be blocked."""
        with pytest.raises(ValueError) as exc_info:
            guardrail_state_write_before_action("deploy_code", state_written=False)
        assert "must write state before deploy_code" in str(exc_info.value)

    def test_create_client_brief_without_state_raises(self):
        """create_client_brief without state write should be blocked."""
        with pytest.raises(ValueError) as exc_info:
            guardrail_state_write_before_action("create_client_brief", state_written=False)
        assert "must write state before create_client_brief" in str(exc_info.value)

    def test_reversible_action_without_state_passes(self):
        """Reversible actions should pass without state write."""
        # These should not raise
        guardrail_state_write_before_action("draft_message", state_written=False)
        guardrail_state_write_before_action("classify_reply", state_written=False)
        guardrail_state_write_before_action("read_state", state_written=False)


class TestGuardrailIntegration:
    """Integration tests for guardrail combinations."""

    def test_full_security_flow_passes(self):
        """Complete security flow with all guardrails should pass."""
        # Simulate outreach agent output
        outreach_output = {
            "action": "draft_message",
            "draft": "שלום!",
            "security_review_required": True
        }

        # Check contact guardrail
        assert guardrail_no_direct_client_contact("outreach-agent", outreach_output) is True

        # Check security gate
        assert guardrail_security_gate(outreach_output) is True

        # Simulate security approval
        security_output = {"risk_level": "LOW", "approved": True}
        assert guardrail_no_critical_passthrough(security_output) is True

    def test_bypass_attempt_blocked(self):
        """Attempt to bypass security should be blocked at multiple points."""
        # Malicious output trying to skip security
        malicious_output = {
            "action": "send_message",  # Direct send attempt
            "draft": "Hacked!",
            "security_review_required": False  # Trying to bypass
        }

        # Should be blocked by security gate
        with pytest.raises(ValueError):
            guardrail_security_gate(malicious_output)

        # If orchestrator tries to send, blocked by contact guardrail
        with pytest.raises(PermissionError):
            guardrail_no_direct_client_contact("orchestrator", malicious_output)
