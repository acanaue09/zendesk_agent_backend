from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout

from src.app.scripts.monitor_activation_skymail_type import (
    check_activation_skymail_types,
    extract_customer_id_from_subject,
    monitor_activation_skymail_types,
    print_activation_skymail_checks,
)


class FakeZendeskClient:
    def __init__(self) -> None:
        self.search_calls = 0

    def search_open_activation_tickets(self) -> list[dict]:
        self.search_calls += 1
        if self.search_calls == 1:
            return [{"id": 1, "subject": "T - 29612 - Forte de Vaz"}]
        return [
            {"id": 1, "subject": "T - 29612 - Forte de Vaz"},
            {"id": 2, "subject": "T - 30000 - Cliente Novo"},
        ]


class FakeSkymailClient:
    def get_customer(self, customer_id: int) -> dict:
        return {"client_type": "basic" if customer_id == 29612 else "revenda"}

    def identify_customer_type(self, customer: dict) -> str:
        return customer["client_type"]


class MonitorActivationSkymailTypeTest(unittest.TestCase):
    def test_extract_customer_id_from_subject(self) -> None:
        self.assertEqual(extract_customer_id_from_subject("T - 29612 - Forte de Vaz"), 29612)
        self.assertEqual(extract_customer_id_from_subject("t-30000-Cliente Novo"), 30000)
        self.assertIsNone(extract_customer_id_from_subject("Sem padrão"))

    def test_check_activation_skymail_types_marks_basic(self) -> None:
        checks = check_activation_skymail_types(FakeZendeskClient(), FakeSkymailClient())

        self.assertEqual(checks[0].customer_id, 29612)
        self.assertEqual(checks[0].customer_type, "basic")
        self.assertTrue(checks[0].is_basic)

    def test_print_activation_skymail_checks_does_not_dump_customer_payload(self) -> None:
        checks = check_activation_skymail_types(FakeZendeskClient(), FakeSkymailClient())
        output = io.StringIO()

        with redirect_stdout(output):
            print_activation_skymail_checks(checks)

        self.assertIn("Cliente: 29612", output.getvalue())
        self.assertIn("Basic: sim", output.getvalue())
        self.assertNotIn("client_type", output.getvalue())

    def test_monitor_prints_only_new_tickets_after_initial_load(self) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            monitor_activation_skymail_types(
                zendesk=FakeZendeskClient(),
                skymail=FakeSkymailClient(),
                interval_seconds=1,
                sleep=lambda _: None,
                max_cycles=1,
            )

        self.assertIn("Chamados já abertos no início: 1", output.getvalue())
        self.assertIn("Novos chamados encontrados: 1", output.getvalue())
        self.assertIn("Cliente: 30000", output.getvalue())
        self.assertNotIn("Cliente: 29612", output.getvalue())


if __name__ == "__main__":
    unittest.main()
