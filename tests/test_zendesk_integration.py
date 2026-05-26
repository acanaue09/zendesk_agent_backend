from __future__ import annotations

import base64
import unittest

from src.app.integrations.zendesk import ZendeskClient, ZendeskConfigError


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self.payload


class ZendeskClientTest(unittest.TestCase):
    def test_search_open_activation_tickets_uses_expected_query(self) -> None:
        calls = []

        def fake_get(url, headers, params, timeout):
            calls.append({"url": url, "headers": headers, "params": params, "timeout": timeout})
            return FakeResponse({"results": [{"id": 123}], "next_page": None})

        client = ZendeskClient(
            base_url="https://example.zendesk.com/",
            email="agent@example.com",
            api_credential="secret-value",
            get=fake_get,
        )

        expected_auth = base64.b64encode(b"agent@example.com/token:secret-value").decode("ascii")
        self.assertEqual(client.search_open_activation_tickets(), [{"id": 123}])
        self.assertEqual(
            calls,
            [
                {
                    "url": "https://example.zendesk.com/api/v2/search.json",
                    "headers": {
                        "Authorization": f"Basic {expected_auth}",
                        "Content-Type": "application/json",
                    },
                    "params": {"query": 'type:ticket status:open group:"Ativação"'},
                    "timeout": 15.0,
                }
            ],
        )

    def test_search_open_activation_tickets_follows_pagination(self) -> None:
        responses = [
            FakeResponse({"results": [{"id": 1}], "next_page": "https://example.zendesk.com/api/v2/search.json?page=2"}),
            FakeResponse({"results": [{"id": 2}], "next_page": None}),
        ]
        calls = []

        def fake_get(url, headers, params, timeout):
            calls.append({"url": url, "params": params})
            return responses.pop(0)

        client = ZendeskClient(
            base_url="https://example.zendesk.com",
            email="agent@example.com",
            api_credential="secret-value",
            get=fake_get,
        )

        self.assertEqual(client.search_open_activation_tickets(), [{"id": 1}, {"id": 2}])
        self.assertEqual(calls[0]["params"], {"query": 'type:ticket status:open group:"Ativação"'})
        self.assertIsNone(calls[1]["params"])

    def test_zendesk_client_requires_credentials(self) -> None:
        with self.assertRaises(ZendeskConfigError):
            ZendeskClient(base_url="", email="agent@example.com", api_credential="secret-value")


if __name__ == "__main__":
    unittest.main()
