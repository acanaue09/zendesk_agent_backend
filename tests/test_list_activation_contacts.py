from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout

from src.app.scripts.list_activation_contacts import (
    ActivationContact,
    extract_activation_contact,
    find_activation_contacts,
    has_skymail_gb,
    monitor_activation_contacts,
    print_activation_contacts,
)


class FakeZendeskClient:
    def __init__(self) -> None:
        self.search_calls = 0

    def search_open_activation_tickets(self) -> list[dict]:
        self.search_calls += 1
        if self.search_calls == 1:
            return [{"id": 123, "description": "Skymail 10GB"}]
        return [
            {"id": 123, "description": "Skymail 10GB"},
            {
                "id": 789,
                "description": "Skymail 50GB\nContato principal/técnico:\n\nNome: Novo Contato\n\nEmail: novo@example.com",
            },
        ]

    def get_ticket_comments(self, ticket_id: int) -> list[dict]:
        return []


class FakeZendeskClientWithSkymailFilter:
    def search_open_activation_tickets(self) -> list[dict]:
        return [
            {
                "id": 123,
                "description": "Skymail 50GB\nContato principal/técnico:\n\nNome: Maria\n\nEmail: maria@example.com",
            },
            {
                "id": 456,
                "description": "Contato principal/técnico:\n\nNome: Joao\n\nEmail: joao@example.com",
            },
        ]

    def get_ticket_comments(self, ticket_id: int) -> list[dict]:
        return []


class ListActivationContactsTest(unittest.TestCase):
    def test_has_skymail_gb_matches_product_text(self) -> None:
        self.assertTrue(has_skymail_gb("Plano Skymail 50GB"))
        self.assertTrue(has_skymail_gb("Produto: SkyMail 25GB"))
        self.assertTrue(has_skymail_gb("Produto: SkyMail Premium 50GB"))
        self.assertTrue(has_skymail_gb("Produto: skymail advanced 100 GB"))
        self.assertFalse(has_skymail_gb("Plano Workspace 50GB"))
        self.assertFalse(has_skymail_gb("Plano SkyMail sem armazenamento"))

    def test_extract_activation_contact_found(self) -> None:
        contact = extract_activation_contact(
            123,
            """
Contato principal/técnico:

Nome: Maria Silva

Email: maria@example.com
""",
        )

        self.assertTrue(contact.found)
        self.assertEqual(contact.name, "Maria Silva")
        self.assertEqual(contact.email, "maria@example.com")

    def test_extract_activation_contact_not_found(self) -> None:
        contact = extract_activation_contact(456, "Sem bloco de contato")

        self.assertFalse(contact.found)
        self.assertEqual(contact.ticket_id, 456)

    def test_print_activation_contacts_separates_each_ticket(self) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            print_activation_contacts(
                [
                    ActivationContact(ticket_id=123, name="Maria Silva", email="maria@example.com"),
                    ActivationContact(ticket_id=456),
                ]
            )

        self.assertIn("Chamado: 123", output.getvalue())
        self.assertIn("Nome: Maria Silva", output.getvalue())
        self.assertIn("Chamado: 456", output.getvalue())
        self.assertIn("não foi encontrado contato no chamado", output.getvalue())

    def test_find_activation_contacts_filters_by_skymail_gb(self) -> None:
        contacts = find_activation_contacts(FakeZendeskClientWithSkymailFilter())

        self.assertEqual([contact.ticket_id for contact in contacts], [123])

    def test_monitor_prints_only_new_tickets_after_initial_load(self) -> None:
        output = io.StringIO()

        with redirect_stdout(output):
            monitor_activation_contacts(
                client=FakeZendeskClient(),
                interval_seconds=1,
                sleep=lambda _: None,
                max_cycles=1,
            )

        self.assertIn("Chamados já abertos no início: 1", output.getvalue())
        self.assertIn("Novos chamados encontrados: 1", output.getvalue())
        self.assertIn("Chamado: 789", output.getvalue())
        self.assertNotIn("Chamado: 123\nContato", output.getvalue())


if __name__ == "__main__":
    unittest.main()
