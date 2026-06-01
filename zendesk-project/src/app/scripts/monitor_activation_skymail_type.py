from __future__ import annotations

import argparse
import re
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any


if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from src.app.integrations.skymail import SkymailClient, SkymailLookupError
from src.app.integrations.zendesk import ZendeskClient


SETUP_MACRO_ID = 26911854494612
CUSTOMER_ID_PATTERNS = (
    re.compile(r"\bT\s*-\s*(?P<customer_id>\d+)\s*-", re.IGNORECASE),
    re.compile(r"^\s*(?P<customer_id>\d+)\s*-"),
)
TECHNICAL_CONTACT_HEADER_PATTERN = re.compile(
    r"Contato (?:principal/)?t[eé]cnico:", re.IGNORECASE
)
TECHNICAL_CONTACT_FIELD_PATTERN = re.compile(
    r"^(Nome|Email|Telefone(?: Celular)?):\s*.+", re.IGNORECASE
)
CONTACT_EMAIL_PATTERN = re.compile(
    r"\bEmail:\s*(?P<email>[^\s<>,;]+@[^\s<>,;?]+)", re.IGNORECASE
)
MACRO_USER_PATTERN = re.compile(
    r"(Usuário:\s*)(?:x+|USUARIO)(?=(?:\s|<|$))", re.IGNORECASE
)


@dataclass(frozen=True)
class ActivationSkymailCheck:
    ticket_id: int
    subject: str
    technical_contact: str = "não identificado"
    customer_id: int | None = None
    customer_type: str | None = None
    error: str | None = None

    @property
    def is_basic(self) -> bool:
        return self.customer_type == "basic"


def extract_customer_id_from_subject(subject: str) -> int | None:
    for pattern in CUSTOMER_ID_PATTERNS:
        match = pattern.search(subject)
        if match:
            return int(match.group("customer_id"))

    return None


def extract_technical_contact(text: str) -> str:
    match = TECHNICAL_CONTACT_HEADER_PATTERN.search(text)
    if not match:
        return "não identificado"

    contact_lines = []
    for line in text[match.end() :].splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if TECHNICAL_CONTACT_FIELD_PATTERN.match(stripped):
            contact_lines.append(stripped)
            continue
        if contact_lines:
            break

    contact = " ".join(contact_lines)
    return contact or "não identificado"


def extract_contact_email(technical_contact: str) -> str | None:
    match = CONTACT_EMAIL_PATTERN.search(technical_contact)
    if not match:
        return None

    return match.group("email").strip()


def replace_macro_user_value(text: str, contact_email: str) -> str:
    return MACRO_USER_PATTERN.sub(rf"\g<1>{contact_email}", text)


def build_macro_ticket_update(
    applied_ticket: dict[str, Any], contact_email: str
) -> dict[str, Any]:
    ticket_update = dict(applied_ticket)
    comment = dict(ticket_update.get("comment") or {})

    if "html_body" in comment:
        comment["html_body"] = replace_macro_user_value(
            str(comment["html_body"]), contact_email
        )
    if "body" in comment:
        comment["body"] = replace_macro_user_value(str(comment["body"]), contact_email)

    comment["public"] = False
    ticket_update["comment"] = comment
    return ticket_update


def apply_setup_macro_with_contact_email(
    zendesk: ZendeskClient,
    ticket_id: int,
    contact_email: str | None,
    macro_id: int = SETUP_MACRO_ID,
) -> str:
    if not contact_email:
        return "macro não aplicada - e-mail do contato não encontrado"

    applied_ticket = zendesk.show_ticket_after_macro(ticket_id, macro_id)
    ticket_update = build_macro_ticket_update(applied_ticket, contact_email)
    zendesk.update_ticket(ticket_id, ticket_update)
    return "macro aplicada com comentário interno"


def check_ticket_skymail_type(
    ticket: dict[str, Any],
    skymail: SkymailClient,
) -> ActivationSkymailCheck:
    ticket_id = int(ticket["id"])
    subject = str(ticket.get("subject") or "")
    technical_contact = extract_technical_contact(str(ticket.get("description") or ""))
    customer_id = extract_customer_id_from_subject(subject)

    if customer_id is None:
        return ActivationSkymailCheck(
            ticket_id=ticket_id,
            subject=subject,
            technical_contact=technical_contact,
            error="ID do cliente não identificado no assunto",
        )

    try:
        customer = skymail.get_customer(customer_id)
        customer_type = skymail.identify_customer_type(customer)
    except SkymailLookupError as exc:
        return ActivationSkymailCheck(
            ticket_id=ticket_id,
            subject=subject,
            technical_contact=technical_contact,
            customer_id=customer_id,
            error=str(exc),
        )

    return ActivationSkymailCheck(
        ticket_id=ticket_id,
        subject=subject,
        technical_contact=technical_contact,
        customer_id=customer_id,
        customer_type=customer_type,
    )


def check_activation_skymail_types(
    zendesk: ZendeskClient | None = None,
    skymail: SkymailClient | None = None,
) -> list[ActivationSkymailCheck]:
    zendesk_client = zendesk or ZendeskClient()
    skymail_client = skymail or SkymailClient()

    return [
        process_activation_ticket(ticket, zendesk_client, skymail_client)
        for ticket in zendesk_client.search_new_activation_tickets()
    ]


def process_activation_ticket_by_id(
    ticket_id: int,
    zendesk: ZendeskClient | None = None,
    skymail: SkymailClient | None = None,
) -> ActivationSkymailCheck:
    zendesk_client = zendesk or ZendeskClient()
    skymail_client = skymail or SkymailClient()
    ticket = zendesk_client.get_ticket(ticket_id)
    return process_activation_ticket(ticket, zendesk_client, skymail_client)


def process_activation_ticket(
    ticket: dict[str, Any],
    zendesk: ZendeskClient,
    skymail: SkymailClient,
) -> ActivationSkymailCheck:
    check = check_ticket_skymail_type(ticket, skymail)
    contact_email = extract_contact_email(check.technical_contact)
    macro_result = apply_setup_macro_with_contact_email(
        zendesk, check.ticket_id, contact_email
    )
    print(f"Chamado {check.ticket_id}: {macro_result}")
    return check


def print_activation_skymail_checks(checks: list[ActivationSkymailCheck]) -> None:
    print(f"Chamados avaliados: {len(checks)}")

    for check in checks:
        print()
        print(f"Chamado: {check.ticket_id}")
        print(f"Assunto: {check.subject or 'Sem assunto'}")
        print(f"Contato técnico: {check.technical_contact}")

        if check.customer_id is None:
            print("Cliente: não identificado")
        else:
            print(f"Cliente: {check.customer_id}")

        if check.error:
            print(f"Resultado: erro - {check.error}")
            continue

        print(f"Tipo Skymail: {check.customer_type}")
        print(f"Basic: {'sim' if check.is_basic else 'não'}")


def monitor_activation_skymail_types(
    zendesk: ZendeskClient | None = None,
    skymail: SkymailClient | None = None,
    interval_seconds: int = 60,
    include_existing: bool = False,
    sleep: Callable[[int], None] = time.sleep,
    max_cycles: int | None = None,
) -> None:
    zendesk_client = zendesk or ZendeskClient()
    skymail_client = skymail or SkymailClient()
    current_tickets = zendesk_client.search_new_activation_tickets()
    seen_ticket_ids = {int(ticket["id"]) for ticket in current_tickets}

    print("Monitorando novos chamados new na fila Ativação para tipo Skymail")
    print(f"Intervalo: {interval_seconds}s")
    print(f"Chamados já abertos no início: {len(seen_ticket_ids)}")

    if include_existing:
        print_activation_skymail_checks(
            [
                process_activation_ticket(ticket, zendesk_client, skymail_client)
                for ticket in current_tickets
            ]
        )

    cycles = 0
    while max_cycles is None or cycles < max_cycles:
        cycles += 1
        sleep(interval_seconds)
        tickets = zendesk_client.search_new_activation_tickets()
        new_tickets = [
            ticket for ticket in tickets if int(ticket["id"]) not in seen_ticket_ids
        ]
        seen_ticket_ids.update(int(ticket["id"]) for ticket in tickets)

        if not new_tickets:
            print("Nenhum novo chamado encontrado.")
            continue

        print()
        print(f"Novos chamados encontrados: {len(new_tickets)}")
        print_activation_skymail_checks(
            [
                process_activation_ticket(ticket, zendesk_client, skymail_client)
                for ticket in new_tickets
            ]
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Monitora a fila Ativação e identifica se o cliente do chamado é basic na Skymail."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Executa uma busca única e encerra.",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Intervalo em segundos entre buscas no modo monitoramento.",
    )
    parser.add_argument(
        "--include-existing",
        action="store_true",
        help="Também avalia os chamados já abertos ao iniciar o monitor.",
    )
    parser.add_argument(
        "--ticket-id",
        type=int,
        help="Processa um chamado específico e encerra, sem alterar o monitor padrão.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.interval < 1:
        raise SystemExit("--interval deve ser maior ou igual a 1")

    if args.ticket_id:
        print_activation_skymail_checks(
            [process_activation_ticket_by_id(args.ticket_id)]
        )
        return

    if args.once:
        print_activation_skymail_checks(check_activation_skymail_types())
        return

    monitor_activation_skymail_types(
        interval_seconds=args.interval,
        include_existing=args.include_existing,
    )


if __name__ == "__main__":
    main()
