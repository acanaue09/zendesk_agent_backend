from __future__ import annotations

import unittest
from datetime import UTC, datetime

from src.app.automations.activation_open_tickets import (
    build_activation_open_ticket_report,
    format_activation_open_ticket_report,
)


class FakeZendeskClient:
    def search_open_activation_tickets(self):
        return [
            {
                "id": 10,
                "subject": "Ativar cliente",
                "status": "open",
                "created_at": "2026-05-21T09:00:00Z",
                "updated_at": "2026-05-22T08:00:00Z",
            }
        ]

    def get_ticket_audits(self, ticket_id):
        return [
            {
                "created_at": "2026-05-22T07:30:00Z",
                "events": [{"type": "Change", "field_name": "status", "value": "open"}],
            }
        ]

    def get_ticket_comments(self, ticket_id):
        return [{"author_id": 99, "created_at": "2026-05-21T09:00:00Z"}]

    def get_user(self, user_id):
        return {"id": user_id, "name": "Maria Cliente", "email": "maria@example.com"}


class ActivationOpenTicketsTest(unittest.TestCase):
    def test_build_report_includes_open_duration_and_first_contact(self) -> None:
        report = build_activation_open_ticket_report(
            client=FakeZendeskClient(),
            now=datetime(2026, 5, 22, 10, 45, tzinfo=UTC),
        )

        self.assertEqual(
            report,
            [
                {
                    "ticket_id": 10,
                    "subject": "Ativar cliente",
                    "status": "open",
                    "open_since": "2026-05-22T07:30:00+00:00",
                    "open_for": "3h 15min",
                    "first_contact": "Maria Cliente",
                }
            ],
        )

    def test_format_report_handles_empty_list(self) -> None:
        self.assertEqual(format_activation_open_ticket_report([]), "Nenhum chamado aberto encontrado na fila Ativação.")

    def test_format_report_outputs_readable_lines(self) -> None:
        output = format_activation_open_ticket_report(
            [
                {
                    "ticket_id": 10,
                    "subject": "Ativar cliente",
                    "open_for": "3h 15min",
                    "first_contact": "Maria Cliente",
                }
            ]
        )

        self.assertIn("#10 | Ativar cliente | aberto ha 3h 15min | primeiro contato: Maria Cliente", output)


if __name__ == "__main__":
    unittest.main()
