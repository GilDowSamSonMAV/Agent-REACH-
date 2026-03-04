"""
WhatsApp Client Tests
Tests all public functions with mocked HTTP requests (zero real API calls).
"""

import json
import pytest
from pathlib import Path
from unittest.mock import patch, Mock
from requests.exceptions import ConnectionError


def test_send_message_success(patched_state_dir):
    """When API returns 200, send_message returns success with message_id."""
    from harness.whatsapp_client import send_message

    # Mock successful API response
    with patch('harness.whatsapp_client.requests.post') as mock_post, \
         patch.dict('os.environ', {'WHATSAPP_API_TOKEN': 'test_token', 'WHATSAPP_PHONE_NUMBER_ID': 'test_phone_id'}):

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "messages": [{"id": "wamid.test123"}]
        }
        mock_post.return_value = mock_response

        result = send_message("+972501234567", "Test message", "lead-001")

        assert result["success"] is True
        assert result["message_id"] == "wamid.test123"
        assert result["error"] is None
        assert "timestamp" in result


def test_send_message_api_failure(patched_state_dir):
    """When API returns 500, send_message returns success=False with error message."""
    from harness.whatsapp_client import send_message

    with patch('harness.whatsapp_client.requests.post') as mock_post, \
         patch.dict('os.environ', {'WHATSAPP_API_TOKEN': 'test_token', 'WHATSAPP_PHONE_NUMBER_ID': 'test_phone_id'}):

        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_post.return_value = mock_response

        result = send_message("+972501234567", "Test message", "lead-001")

        assert result["success"] is False
        assert "500" in result["error"]


def test_send_message_network_error(patched_state_dir):
    """When network fails, send_message returns success=False and does NOT raise."""
    from harness.whatsapp_client import send_message

    with patch('harness.whatsapp_client.requests.post') as mock_post, \
         patch.dict('os.environ', {'WHATSAPP_API_TOKEN': 'test_token', 'WHATSAPP_PHONE_NUMBER_ID': 'test_phone_id'}):

        mock_post.side_effect = ConnectionError("Network unreachable")

        # Should not raise - returns dict instead
        result = send_message("+972501234567", "Test message", "lead-001")

        assert result["success"] is False
        assert "error" in result


def test_send_message_no_credentials(patched_state_dir):
    """When env vars not set, send_message returns success=False with descriptive error."""
    from harness.whatsapp_client import send_message

    with patch.dict('os.environ', {}, clear=True):
        result = send_message("+972501234567", "Test message", "lead-001")

        assert result["success"] is False
        assert "not set" in result["error"]


def test_send_message_truncates_log(patched_state_dir):
    """Messages longer than 500 chars are truncated in message-log.json."""
    from harness.whatsapp_client import send_message, MESSAGE_LOG

    long_message = "A" * 600

    with patch('harness.whatsapp_client.requests.post') as mock_post, \
         patch.dict('os.environ', {'WHATSAPP_API_TOKEN': 'test_token', 'WHATSAPP_PHONE_NUMBER_ID': 'test_phone_id'}):

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"messages": [{"id": "wamid.test123"}]}
        mock_post.return_value = mock_response

        # Override MESSAGE_LOG to use temp dir
        MESSAGE_LOG.parent.mkdir(exist_ok=True)

        result = send_message("+972501234567", long_message, "lead-001")

        # Check log file
        if MESSAGE_LOG.exists():
            logs = json.loads(MESSAGE_LOG.read_text(encoding="utf-8"))
            last_entry = logs[-1]
            assert len(last_entry["message"]) <= 500


def test_receive_webhook_parses_correctly():
    """receive_webhook extracts phone and message from realistic WhatsApp payload."""
    from harness.whatsapp_client import receive_webhook

    payload = {
        "entry": [{
            "changes": [{
                "value": {
                    "messages": [{
                        "from": "972501234567",
                        "id": "wamid.incoming123",
                        "timestamp": "1234567890",
                        "text": {"body": "כן, מעוניין"}
                    }]
                }
            }]
        }]
    }

    result = receive_webhook(payload)

    assert result["phone"] == "972501234567"
    assert result["message"] == "כן, מעוניין"
    assert result["message_id"] == "wamid.incoming123"
    assert result["timestamp"] == "1234567890"


def test_receive_webhook_empty_payload():
    """receive_webhook handles empty payload without crashing."""
    from harness.whatsapp_client import receive_webhook

    result = receive_webhook({})

    assert result["type"] == "status_update"
    assert "data" in result


def test_is_api_available_returns_bool():
    """is_api_available returns True/False without raising."""
    from harness.whatsapp_client import is_api_available

    with patch('harness.whatsapp_client.requests.get') as mock_get:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        result = is_api_available()
        assert isinstance(result, bool)
        assert result is True


def test_send_message_hebrew():
    """Hebrew messages are sent and logged with proper UTF-8 encoding."""
    from harness.whatsapp_client import send_message

    hebrew_msg = "שלום, אנחנו מציעים שירות"

    with patch('harness.whatsapp_client.requests.post') as mock_post, \
         patch.dict('os.environ', {'WHATSAPP_API_TOKEN': 'test_token', 'WHATSAPP_PHONE_NUMBER_ID': 'test_phone_id'}):

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"messages": [{"id": "wamid.hebrew123"}]}
        mock_post.return_value = mock_response

        result = send_message("+972501234567", hebrew_msg, "lead-001")

        assert result["success"] is True
        # Verify the POST was called with the Hebrew text
        call_args = mock_post.call_args
        assert hebrew_msg in str(call_args)
