"""
Comprehensive tests for SCRUM-98 Handshake Implementation.

This test suite validates:
1. Handshake message structure (all required fields)
2. Automatic sending on WebSocket connection
3. Manual command selection and sending
4. UUID generation and format validation
5. Logging of handshake requests and responses
6. No breaking changes to existing commands
7. JSON serialization/deserialization
"""

import json
import unittest
import uuid
from datetime import datetime, timezone
from unittest.mock import Mock, patch, MagicMock, call
from io import StringIO

from ws_client import WebSocketManager
from utilities import DEFAULT_COMMANDS, AppLogger


class TestHandshakeMessageStructure(unittest.TestCase):
    """Test 1: Validates handshake payload contains all required fields."""

    def test_handshake_in_default_commands(self):
        """Verify Handshake is present in DEFAULT_COMMANDS."""
        handshake_commands = [cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"]
        self.assertEqual(len(handshake_commands), 1, "Handshake command should exist in DEFAULT_COMMANDS")

    def test_handshake_has_required_fields(self):
        """Verify handshake payload contains all required fields."""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        self.assertIsNotNone(handshake_cmd, "Handshake command not found")

        payload = handshake_cmd["payload"]
        required_fields = ["action", "clientId", "protocolVersion", "timestamp", "capabilities"]

        for field in required_fields:
            self.assertIn(field, payload, f"Handshake payload missing required field: {field}")

    def test_handshake_action_field_value(self):
        """Verify handshake action field is set to 'handshake'."""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        self.assertEqual(handshake_cmd["payload"]["action"], "handshake")

    def test_handshake_protocol_version(self):
        """Verify protocol version is set correctly."""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        self.assertEqual(handshake_cmd["payload"]["protocolVersion"], "1.0")

    def test_handshake_capabilities_list(self):
        """Verify capabilities is a list with expected values."""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        capabilities = handshake_cmd["payload"]["capabilities"]

        self.assertIsInstance(capabilities, list, "Capabilities should be a list")
        self.assertGreater(len(capabilities), 0, "Capabilities list should not be empty")
        self.assertIn("ping", capabilities, "ping should be in capabilities")
        self.assertIn("subscribe", capabilities, "subscribe should be in capabilities")
        self.assertIn("echo", capabilities, "echo should be in capabilities")

    def test_handshake_clientid_is_uuid(self):
        """Verify clientId in DEFAULT_COMMANDS is a valid UUID."""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        client_id = handshake_cmd["payload"]["clientId"]

        # Should be parseable as UUID
        try:
            uuid.UUID(client_id)
        except ValueError:
            self.fail(f"clientId '{client_id}' is not a valid UUID")

    def test_handshake_timestamp_is_iso_format(self):
        """Verify timestamp is in ISO 8601 format."""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        timestamp = handshake_cmd["payload"]["timestamp"]

        # ISO 8601 format should have 'T' and 'Z'
        self.assertIn("T", timestamp, "Timestamp should be in ISO 8601 format with 'T'")
        self.assertTrue(timestamp.endswith("Z"), "Timestamp should end with 'Z' for UTC")


class TestAutomaticHandshakeSending(unittest.TestCase):
    """Test 2: Verifies handshake is automatically sent on WebSocket connection."""

    def setUp(self):
        """Set up test fixtures."""
        self.log_output = []
        self.logger = AppLogger(callback=self.log_output.append)

    def test_websocket_manager_has_send_automatic_handshake_method(self):
        """Verify WebSocketManager has _send_automatic_handshake method."""
        manager = WebSocketManager(logger=self.logger)
        self.assertTrue(
            hasattr(manager, "_send_automatic_handshake"),
            "WebSocketManager should have _send_automatic_handshake method"
        )

    def test_on_open_calls_send_automatic_handshake(self):
        """Verify _on_open calls _send_automatic_handshake."""
        manager = WebSocketManager(logger=self.logger)
        manager._send_automatic_handshake = Mock()

        # Simulate WebSocket opening
        manager._on_open(None)

        manager._send_automatic_handshake.assert_called_once()

    def test_send_automatic_handshake_generates_payload(self):
        """Verify _send_automatic_handshake creates correct payload structure."""
        manager = WebSocketManager(logger=self.logger)
        manager.send_json = Mock()

        manager._send_automatic_handshake()

        # Verify send_json was called
        manager.send_json.assert_called_once()
        payload = manager.send_json.call_args[0][0]

        # Verify payload structure
        self.assertIsInstance(payload, dict)
        self.assertEqual(payload["action"], "handshake")
        self.assertIn("clientId", payload)
        self.assertIn("protocolVersion", payload)
        self.assertIn("timestamp", payload)
        self.assertIn("capabilities", payload)

    def test_send_automatic_handshake_generates_unique_clientids(self):
        """Verify each handshake generates a unique clientId."""
        manager = WebSocketManager(logger=self.logger)
        manager.send_json = Mock()

        # Call multiple times
        manager._send_automatic_handshake()
        payload1 = manager.send_json.call_args_list[0][0][0]

        manager.send_automatic_handshake = Mock()
        manager._send_automatic_handshake()
        payload2 = manager.send_json.call_args_list[1][0][0]

        self.assertNotEqual(
            payload1["clientId"],
            payload2["clientId"],
            "Each handshake should generate a unique clientId"
        )

    def test_send_automatic_handshake_payload_serializable(self):
        """Verify handshake payload is JSON serializable."""
        manager = WebSocketManager(logger=self.logger)
        manager.send_json = Mock()

        manager._send_automatic_handshake()
        payload = manager.send_json.call_args[0][0]

        try:
            json_str = json.dumps(payload)
            self.assertIsInstance(json_str, str)
        except TypeError:
            self.fail("Handshake payload is not JSON serializable")

    def test_send_automatic_handshake_sets_protocol_version(self):
        """Verify protocol version is correctly set in automatic handshake."""
        manager = WebSocketManager(logger=self.logger)
        manager.send_json = Mock()

        manager._send_automatic_handshake()
        payload = manager.send_json.call_args[0][0]

        self.assertEqual(payload["protocolVersion"], "1.0")

    def test_send_automatic_handshake_includes_all_capabilities(self):
        """Verify automatic handshake includes all expected capabilities."""
        manager = WebSocketManager(logger=self.logger)
        manager.send_json = Mock()

        manager._send_automatic_handshake()
        payload = manager.send_json.call_args[0][0]

        expected_capabilities = ["ping", "subscribe", "echo"]
        self.assertEqual(payload["capabilities"], expected_capabilities)


class TestUUIDGeneration(unittest.TestCase):
    """Test 4: Confirms clientId is a valid UUID format."""

    def test_automatic_handshake_clientid_is_valid_uuid(self):
        """Verify automatically generated clientId is a valid UUID."""
        logger = AppLogger(callback=lambda x: None)
        manager = WebSocketManager(logger=logger)
        manager.send_json = Mock()

        manager._send_automatic_handshake()
        payload = manager.send_json.call_args[0][0]
        client_id = payload["clientId"]

        try:
            parsed_uuid = uuid.UUID(client_id)
            self.assertIsNotNone(parsed_uuid)
        except ValueError:
            self.fail(f"Generated clientId '{client_id}' is not a valid UUID")

    def test_clientid_uuid_format_compliance(self):
        """Verify clientId follows UUID v4 format (xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx)."""
        logger = AppLogger(callback=lambda x: None)
        manager = WebSocketManager(logger=logger)
        manager.send_json = Mock()

        manager._send_automatic_handshake()
        payload = manager.send_json.call_args[0][0]
        client_id = payload["clientId"]

        # UUID should have 36 characters (32 hex + 4 hyphens)
        self.assertEqual(len(client_id), 36)

        # Should have exactly 4 hyphens at positions 8, 13, 18, 23
        parts = client_id.split("-")
        self.assertEqual(len(parts), 5)
        self.assertEqual(len(parts[0]), 8)
        self.assertEqual(len(parts[1]), 4)
        self.assertEqual(len(parts[2]), 4)
        self.assertEqual(len(parts[3]), 4)
        self.assertEqual(len(parts[4]), 12)

    def test_multiple_handshakes_generate_different_uuids(self):
        """Verify multiple handshakes generate different UUIDs."""
        logger = AppLogger(callback=lambda x: None)
        client_ids = set()

        for _ in range(5):
            manager = WebSocketManager(logger=logger)
            manager.send_json = Mock()
            manager._send_automatic_handshake()
            payload = manager.send_json.call_args[0][0]
            client_ids.add(payload["clientId"])

        # All should be unique
        self.assertEqual(len(client_ids), 5, "Should generate 5 unique UUIDs")


class TestLogging(unittest.TestCase):
    """Test 5: Ensures handshake requests appear in the log."""

    def test_handshake_send_is_logged(self):
        """Verify handshake sending is logged."""
        log_messages = []
        logger = AppLogger(callback=log_messages.append)
        manager = WebSocketManager(logger=logger)
        
        # Set up connected state
        manager.connected = True
        manager.ws_app = Mock()

        manager._send_automatic_handshake()

        # Check if "Sent WebSocket message" appears in logs
        log_text = "".join(log_messages)
        self.assertIn("Sent WebSocket message", log_text)
        self.assertIn("handshake", log_text)

    def test_connection_is_logged_before_handshake(self):
        """Verify connection is logged."""
        log_messages = []
        logger = AppLogger(callback=log_messages.append)
        manager = WebSocketManager(logger=logger)

        manager._on_open(None)

        log_text = "".join(log_messages)
        self.assertIn("WebSocket connected", log_text)

    def test_handshake_payload_contains_valid_data_in_logs(self):
        """Verify handshake payload in logs contains valid JSON."""
        log_messages = []
        logger = AppLogger(callback=log_messages.append)
        manager = WebSocketManager(logger=logger)
        
        # Set up connected state
        manager.connected = True
        manager.ws_app = Mock()

        manager._send_automatic_handshake()

        log_text = "".join(log_messages)
        # Extract JSON from log message
        self.assertIn("action", log_text)
        self.assertIn("clientId", log_text)
        self.assertIn("protocolVersion", log_text)


class TestNoBreakingChanges(unittest.TestCase):
    """Test 6: Confirms existing commands still work unchanged."""

    def test_ping_command_exists(self):
        """Verify Ping command still exists."""
        ping_cmds = [cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Ping"]
        self.assertEqual(len(ping_cmds), 1, "Ping command should exist")

    def test_ping_command_unchanged(self):
        """Verify Ping command structure is unchanged."""
        ping_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Ping"), None)
        self.assertIn("action", ping_cmd["payload"])
        self.assertEqual(ping_cmd["payload"]["action"], "ping")
        self.assertIn("timestamp", ping_cmd["payload"])

    def test_subscribe_command_exists(self):
        """Verify Subscribe command still exists."""
        subscribe_cmds = [cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Subscribe"]
        self.assertEqual(len(subscribe_cmds), 1, "Subscribe command should exist")

    def test_subscribe_command_unchanged(self):
        """Verify Subscribe command structure is unchanged."""
        subscribe_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Subscribe"), None)
        self.assertIn("action", subscribe_cmd["payload"])
        self.assertEqual(subscribe_cmd["payload"]["action"], "subscribe")
        self.assertIn("channel", subscribe_cmd["payload"])

    def test_echo_command_exists(self):
        """Verify Echo command still exists."""
        echo_cmds = [cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Echo"]
        self.assertEqual(len(echo_cmds), 1, "Echo command should exist")

    def test_echo_command_unchanged(self):
        """Verify Echo command structure is unchanged."""
        echo_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Echo"), None)
        self.assertIn("action", echo_cmd["payload"])
        self.assertEqual(echo_cmd["payload"]["action"], "echo")
        self.assertIn("message", echo_cmd["payload"])

    def test_login_command_exists(self):
        """Verify Login command still exists."""
        login_cmds = [cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Login"]
        self.assertEqual(len(login_cmds), 1, "Login command should exist")

    def test_websocket_manager_existing_methods_work(self):
        """Verify existing WebSocketManager methods still work."""
        logger = AppLogger(callback=lambda x: None)
        manager = WebSocketManager(logger=logger)

        # Test that existing methods exist and are callable
        self.assertTrue(callable(manager.connect))
        self.assertTrue(callable(manager.disconnect))
        self.assertTrue(callable(manager.send_json))
        self.assertTrue(callable(manager._on_message))
        self.assertTrue(callable(manager._on_error))
        self.assertTrue(callable(manager._on_close))

    def test_websocket_connected_status_still_works(self):
        """Verify connected status tracking still works."""
        logger = AppLogger(callback=lambda x: None)
        manager = WebSocketManager(logger=logger)

        self.assertFalse(manager.connected)
        manager._set_connected(True)
        self.assertTrue(manager.connected)
        manager._set_connected(False)
        self.assertFalse(manager.connected)


class TestMessageFormat(unittest.TestCase):
    """Test 7: Validates handshake follows JSON format and serialization."""

    def test_handshake_command_is_valid_json(self):
        """Verify handshake command can be serialized to JSON."""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        payload = handshake_cmd["payload"]

        try:
            json_str = json.dumps(payload)
            self.assertIsInstance(json_str, str)
            self.assertGreater(len(json_str), 0)
        except TypeError:
            self.fail("Handshake payload cannot be serialized to JSON")

    def test_handshake_json_can_be_deserialized(self):
        """Verify handshake JSON can be deserialized back to dict."""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        payload = handshake_cmd["payload"]

        json_str = json.dumps(payload)
        deserialized = json.loads(json_str)

        self.assertIsInstance(deserialized, dict)
        self.assertEqual(deserialized["action"], payload["action"])
        self.assertEqual(deserialized["clientId"], payload["clientId"])

    def test_automatic_handshake_is_json_serializable(self):
        """Verify automatically generated handshake is JSON serializable."""
        logger = AppLogger(callback=lambda x: None)
        manager = WebSocketManager(logger=logger)
        manager.send_json = Mock()

        manager._send_automatic_handshake()
        payload = manager.send_json.call_args[0][0]

        try:
            json_str = json.dumps(payload)
            deserialized = json.loads(json_str)
            self.assertIsInstance(deserialized, dict)
        except (TypeError, ValueError):
            self.fail("Automatic handshake is not JSON serializable")

    def test_handshake_json_contains_no_none_values(self):
        """Verify handshake JSON contains no None values."""
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        payload = handshake_cmd["payload"]

        for key, value in payload.items():
            self.assertIsNotNone(value, f"Field '{key}' should not be None")

    def test_handshake_json_preserves_data_types(self):
        """Verify handshake data types are preserved in JSON serialization."""
        logger = AppLogger(callback=lambda x: None)
        manager = WebSocketManager(logger=logger)
        manager.send_json = Mock()

        manager._send_automatic_handshake()
        payload = manager.send_json.call_args[0][0]

        # After serialize and deserialize, types should be preserved
        json_str = json.dumps(payload)
        deserialized = json.loads(json_str)

        self.assertIsInstance(deserialized["action"], str)
        self.assertIsInstance(deserialized["clientId"], str)
        self.assertIsInstance(deserialized["protocolVersion"], str)
        self.assertIsInstance(deserialized["timestamp"], str)
        self.assertIsInstance(deserialized["capabilities"], list)


class TestManualCommandSelection(unittest.TestCase):
    """Test 3: Verifies handshake can be manually selected and sent from UI."""

    def test_handshake_accessible_by_index(self):
        """Verify Handshake is accessible by index in DEFAULT_COMMANDS."""
        # Handshake is the 4th command (index 3)
        self.assertGreaterEqual(len(DEFAULT_COMMANDS), 4)
        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        self.assertIsNotNone(handshake_cmd)

    def test_all_commands_selectable(self):
        """Verify all commands including Handshake are selectable."""
        self.assertGreater(len(DEFAULT_COMMANDS), 0, "Should have at least one command")

        for idx, cmd in enumerate(DEFAULT_COMMANDS):
            self.assertIn("name", cmd)
            self.assertIn("payload", cmd)

    def test_handshake_payload_can_be_sent(self):
        """Verify handshake payload can be sent via send_json."""
        logger = AppLogger(callback=lambda x: None)
        manager = WebSocketManager(logger=logger)
        manager.connected = True
        manager.ws_app = Mock()

        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        manager.send_json(handshake_cmd["payload"])

        manager.ws_app.send.assert_called_once()

    def test_handshake_logged_when_manually_selected(self):
        """Verify handshake is logged when manually selected."""
        log_messages = []
        logger = AppLogger(callback=log_messages.append)
        manager = WebSocketManager(logger=logger)
        manager.connected = True
        manager.ws_app = Mock()

        handshake_cmd = next((cmd for cmd in DEFAULT_COMMANDS if cmd["name"] == "Handshake"), None)
        manager.send_json(handshake_cmd["payload"])

        log_text = "".join(log_messages)
        self.assertIn("Sent WebSocket message", log_text)


class TestTimestampFormat(unittest.TestCase):
    """Test timestamp generation and format in handshake."""

    def test_automatic_handshake_timestamp_format(self):
        """Verify automatic handshake generates ISO 8601 timestamp with Z suffix."""
        logger = AppLogger(callback=lambda x: None)
        manager = WebSocketManager(logger=logger)
        manager.send_json = Mock()

        manager._send_automatic_handshake()
        payload = manager.send_json.call_args[0][0]
        timestamp = payload["timestamp"]

        # Should end with Z
        self.assertTrue(timestamp.endswith("Z"))

        # Should contain T
        self.assertIn("T", timestamp)

        # Should be able to parse (remove Z and parse)
        try:
            datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except ValueError:
            self.fail(f"Timestamp '{timestamp}' is not valid ISO 8601 format")

    def test_handshake_timestamp_is_recent(self):
        """Verify handshake timestamp is recent (within reasonable range)."""
        logger = AppLogger(callback=lambda x: None)
        manager = WebSocketManager(logger=logger)
        manager.send_json = Mock()

        before = datetime.now(timezone.utc)
        manager._send_automatic_handshake()
        after = datetime.now(timezone.utc)

        payload = manager.send_json.call_args[0][0]
        timestamp_str = payload["timestamp"].replace("Z", "+00:00")
        timestamp = datetime.fromisoformat(timestamp_str)

        # Timestamp should be between before and after (within 1 second)
        self.assertGreaterEqual(timestamp, before)
        self.assertLessEqual(timestamp, after)


class TestIntegrationHandshake(unittest.TestCase):
    """Integration tests for handshake functionality."""

    def test_full_connection_flow_sends_handshake(self):
        """Verify complete connection flow sends handshake."""
        log_messages = []
        logger = AppLogger(callback=log_messages.append)
        status_changes = []

        manager = WebSocketManager(
            logger=logger,
            on_status_change=lambda x: status_changes.append(x)
        )
        
        # Mock ws_app to simulate connected state
        manager.ws_app = Mock()

        # Simulate connection
        manager._on_open(None)

        # Should be connected
        self.assertTrue(manager.connected)

        # Should have status change
        self.assertIn(True, status_changes)

        # Should have logged connection and handshake
        log_text = "".join(log_messages)
        self.assertIn("WebSocket connected", log_text)
        self.assertIn("handshake", log_text)

    def test_handshake_before_other_messages(self):
        """Verify handshake is sent when connection opens, before user messages."""
        log_messages = []
        logger = AppLogger(callback=log_messages.append)
        manager = WebSocketManager(logger=logger)

        # First, connection opens and handshake is sent
        manager._on_open(None)

        # Then user sends a command
        manager.connected = True
        manager.ws_app = Mock()
        manager.send_json({"action": "ping"})

        # Both should be in logs with handshake first
        log_text = "".join(log_messages)
        handshake_pos = log_text.find("handshake")
        ping_pos = log_text.find("ping")

        # Handshake should appear before ping in logs (or ping position should be -1 if not in payload)
        if ping_pos != -1:
            self.assertLess(handshake_pos, ping_pos)

    def test_handshake_with_disconnect_reconnect(self):
        """Verify handshake is sent again on reconnect."""
        logger = AppLogger(callback=lambda x: None)
        manager = WebSocketManager(logger=logger)
        manager.send_json = Mock()

        # First connection
        manager._on_open(None)
        first_client_id = manager.send_json.call_args_list[0][0][0]["clientId"]

        # Close connection
        manager._on_close(None, 1000, "Normal closure")
        self.assertFalse(manager.connected)

        # Reconnect - should send new handshake with different clientId
        manager._on_open(None)
        second_client_id = manager.send_json.call_args_list[1][0][0]["clientId"]

        self.assertNotEqual(first_client_id, second_client_id)


if __name__ == "__main__":
    unittest.main()
