import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import unittest
from unittest.mock import MagicMock, patch
from common.event_bus import (
    EVENT_BOOKING_CREATED,
    EVENT_BOOKING_EXPIRED,
    EVENT_EVENT_CREATED,
    EVENT_PAYMENT_FAILED,
    EVENT_PAYMENT_SUCCESS,
    EVENT_TICKET_GENERATED,
    EVENT_USER_CREATED,
    EventBus,
)


class EventBusUnitTests(unittest.TestCase):
    def setUp(self):
        self.bus = EventBus()

    def test_publish_simulated_when_offline(self):
        # When RabbitMQ connection returns None, publish should return True (offline fallback)
        with patch.object(self.bus, "_get_connection", return_value=(None, None)):
            success = self.bus.publish(
                EVENT_USER_CREATED,
                {"user_id": "123", "email": "test@ticketgo.uz"}
            )
            self.assertTrue(success)

    def test_publish_with_active_channel(self):
        mock_conn = MagicMock()
        mock_channel = MagicMock()
        with patch.object(self.bus, "_get_connection", return_value=(mock_conn, mock_channel)):
            success = self.bus.publish(
                EVENT_PAYMENT_SUCCESS,
                {"booking_id": "book-1", "payment_id": "pay-1", "amount": "50000"}
            )
            self.assertTrue(success)
            self.assertTrue(mock_channel.basic_publish.called)
            mock_conn.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
