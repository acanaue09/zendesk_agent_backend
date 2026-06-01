from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout

from src.app.scripts.monitor_activation_skymail_type import (
    build_macro_ticket_update,
    check_activation_skymail_types,
    extract_customer_id_from_subject,
    extract_contact_email,
    extract_technical_contact,
    monitor_activation_skymail_types,
    print_activation_skymail_checks,
    process_activation_ticket,
    process_activation_ticket_by_id,
)


class FakeZendeskClient:
    def __init__(self) -> None:
        self.search_calls = 0
        self.updated_tickets = []

    def search_new_activation_tickets(self) -> list[dict]:
        self.search_calls += 1
        if self.search_calls == 1:
            return [
                {
                    "id": 1,
                    "subject": "T - 29612 - Forte de Vaz",
                    "description": "Contato técnico:\nNome: Maria\nEmail: maria@example.com\n\nProduto",
                }
            ]
        return [
            {
                "id": 1,
                "subject": "T - 29612 - Forte de Vaz",
                "description": "Contato técnico:\nNome: Maria\nEmail: maria@example.com\n\nProduto",
            },
            {
                "id": 2,
                "subject": "T - 30000 - Cliente Novo",
                "description": "Contato principal/técnico:\nNome: Joao\nEmail: joao@example.com\n\nProduto",
            },
        ]

    def show_ticket_after_macro(self, ticket_id: int, macro_id: int) -> dict:
        return {
            "comment": {
                "body": "https://painel.skymail.net.br\nUsuário: xxxxxxxxxx\nSenha: xxxxxxxxx",
                "public": True,
            }
        }

    def update_ticket(self, ticket_id: int, ticket_payload: dict) -> dict:
        self.updated_tickets.append((ticket_id, ticket_payload))
        return {"ticket": {"id": ticket_id}}


class FakeZendeskClientForTicket(FakeZendeskClient):
    def get_ticket(self, ticket_id: int) -> dict:
        return {
            "id": ticket_id,
            "subject": "T - 29612 - Ticket especifico",
            "description": "Contato técnico:\nNome: Maria\nEmail: maria@example.com\n\nProduto",
        }


class FakeZendeskClientWithoutEmail(FakeZendeskClient):
    def search_new_activation_tickets(self) -> list[dict]:
        return [
            {
                "id": 3,
                "subject": "T - 29612 - Sem Email",
                "description": "Contato técnico:\nNome: Maria\n\nProduto",
            }
        ]

    def get_ticket(self, ticket_id: int) -> dict:
        return {
            "id": ticket_id,
            "subject": "T - 29612 - Sem Email",
            "description": "Contato técnico:\nNome: Maria\n\nProduto",
        }


class FakeSkymailClient:
    def get_customer(self, customer_id: int) -> dict:
        return {"client_type": "basic" if customer_id == 29612 else "revenda"}

    def identify_customer_type(self, customer: dict) -> str:
        return customer["client_type"]


class MonitorActivationSkymailTypeTest(unittest.TestCase):
    def test_extract_customer_id_from_subject(self) -> None:
        self.assertEqual(
            extract_customer_id_from_subject("T - 29612 - Forte de Vaz"), 29612
        )
        self.assertEqual(
            extract_customer_id_from_subject("t-30000-Cliente Novo"), 30000
        )
        self.assertEqual(
            extract_customer_id_from_subject("23026 - [SKYMAIL] Acanaue de Melo Souza"),
            23026,
        )
        self.assertIsNone(extract_customer_id_from_subject("Sem padrão"))

    def test_extract_technical_contact_from_description(self) -> None:
        contact = extract_technical_contact(
            "Contato principal/técnico:\n\nNome: Maria\n\nEmail: maria@example.com\n\nTelefone Celular: 41999999999\n\nProduto"
        )

        self.assertEqual(
            contact,
            "Nome: Maria Email: maria@example.com Telefone Celular: 41999999999",
        )

    def test_extract_contact_email(self) -> None:
        self.assertEqual(
            extract_contact_email("Nome: Maria Email: maria@example.com"),
            "maria@example.com",
        )
        self.assertIsNone(extract_contact_email("Nome: Maria"))

    def test_build_macro_ticket_update_replaces_user_and_forces_internal_comment(
        self,
    ) -> None:
        update = build_macro_ticket_update(
            {
                "comment": {
                    "body": "https://painel.skymail.net.br\nUsuário: xxxxxxxxxx\nSenha: xxxxxxxxx",
                    "public": True,
                }
            },
            "maria@example.com",
        )

        self.assertEqual(
            update["comment"]["body"],
            "https://painel.skymail.net.br\nUsuário: maria@example.com\nSenha: xxxxxxxxx",
        )
        self.assertFalse(update["comment"]["public"])

    def test_check_activation_skymail_types_marks_basic(self) -> None:
        zendesk = FakeZendeskClient()
        checks = check_activation_skymail_types(zendesk, FakeSkymailClient())

        self.assertEqual(checks[0].customer_id, 29612)
        self.assertEqual(
            checks[0].technical_contact, "Nome: Maria Email: maria@example.com"
        )
        self.assertEqual(checks[0].customer_type, "basic")
        self.assertTrue(checks[0].is_basic)
        self.assertEqual(zendesk.updated_tickets[0][0], 1)
        self.assertIn(
            "Usuário: maria@example.com",
            zendesk.updated_tickets[0][1]["comment"]["body"],
        )
        self.assertFalse(zendesk.updated_tickets[0][1]["comment"]["public"])

    def test_process_activation_ticket_skips_macro_without_valid_email(self) -> None:
        zendesk = FakeZendeskClientWithoutEmail()
        ticket = zendesk.search_new_activation_tickets()[0]

        check = process_activation_ticket(ticket, zendesk, FakeSkymailClient())

        self.assertEqual(check.ticket_id, 3)
        self.assertEqual(zendesk.updated_tickets, [])

    def test_process_activation_ticket_by_id_uses_ticket_558279_email(self) -> None:
        zendesk = FakeZendeskClientForTicket()

        check = process_activation_ticket_by_id(558279, zendesk, FakeSkymailClient())

        self.assertEqual(check.ticket_id, 558279)
        self.assertEqual(zendesk.updated_tickets[0][0], 558279)
        self.assertEqual(
            zendesk.updated_tickets[0][1]["comment"]["body"],
            "https://painel.skymail.net.br\nUsuário: maria@example.com\nSenha: xxxxxxxxx",
        )
        self.assertFalse(zendesk.updated_tickets[0][1]["comment"]["public"])

    def test_process_activation_ticket_by_id_skips_ticket_558279_without_email(
        self,
    ) -> None:
        zendesk = FakeZendeskClientWithoutEmail()

        check = process_activation_ticket_by_id(558279, zendesk, FakeSkymailClient())

        self.assertEqual(check.ticket_id, 558279)
        self.assertEqual(zendesk.updated_tickets, [])

    def test_print_activation_skymail_checks_does_not_dump_customer_payload(
        self,
    ) -> None:
        checks = check_activation_skymail_types(
            FakeZendeskClient(), FakeSkymailClient()
        )
        output = io.StringIO()

        with redirect_stdout(output):
            print_activation_skymail_checks(checks)

        self.assertIn("Cliente: 29612", output.getvalue())
        self.assertIn(
            "Contato técnico: Nome: Maria Email: maria@example.com", output.getvalue()
        )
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
