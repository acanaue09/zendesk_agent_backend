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


CUSTOMER_ID_PATTERN = re.compile(r"\bT\s*-\s*(?P<customer_id>\d+)\s*-", re.IGNORECASE)


@dataclass(frozen=True)
class ActivationSkymailCheck:
    ticket_id: int
    subject: str
    customer_id: int | None = None
    customer_type: str | None = None
    error: str | None = None

    @property
    def is_basic(self) -> bool:
        return self.customer_type == "basic"


def extract_customer_id_from_subject(subject: str) -> int | None:
    match = CUSTOMER_ID_PATTERN.search(subject)
    if not match:
        return None

    return int(match.group("customer_id"))


def check_ticket_skymail_type(
    ticket: dict[str, Any],
    skymail: SkymailClient,
) -> ActivationSkymailCheck:
    ticket_id = int(ticket["id"])
    subject = str(ticket.get("subject") or "")
    customer_id = extract_customer_id_from_subject(subject)

    if customer_id is None:
        return ActivationSkymailCheck(
            ticket_id=ticket_id,
            subject=subject,
            error="ID do cliente não identificado no assunto",
        )

    try:
        customer = skymail.get_customer(customer_id)
        customer_type = skymail.identify_customer_type(customer)
    except SkymailLookupError as exc:
        return ActivationSkymailCheck(
            ticket_id=ticket_id,
            subject=subject,
            customer_id=customer_id,
            error=str(exc),
        )

    return ActivationSkymailCheck(
        ticket_id=ticket_id,
        subject=subject,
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
        check_ticket_skymail_type(ticket, skymail_client)
        for ticket in zendesk_client.search_open_activation_tickets()
    ]


def print_activation_skymail_checks(checks: list[ActivationSkymailCheck]) -> None:
    print(f"Chamados avaliados: {len(checks)}")

    for check in checks:
        print()
        print(f"Chamado: {check.ticket_id}")
        print(f"Assunto: {check.subject or 'Sem assunto'}")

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
    current_tickets = zendesk_client.search_open_activation_tickets()
    seen_ticket_ids = {int(ticket["id"]) for ticket in current_tickets}

    print("Monitorando novos chamados open na fila Ativação para tipo Skymail")
    print(f"Intervalo: {interval_seconds}s")
    print(f"Chamados já abertos no início: {len(seen_ticket_ids)}")

    if include_existing:
        print_activation_skymail_checks(
            [check_ticket_skymail_type(ticket, skymail_client) for ticket in current_tickets]
        )

    cycles = 0
    while max_cycles is None or cycles < max_cycles:
        cycles += 1
        sleep(interval_seconds)
        tickets = zendesk_client.search_open_activation_tickets()
        new_tickets = [ticket for ticket in tickets if int(ticket["id"]) not in seen_ticket_ids]
        seen_ticket_ids.update(int(ticket["id"]) for ticket in tickets)

        if not new_tickets:
            print("Nenhum novo chamado encontrado.")
            continue

        print()
        print(f"Novos chamados encontrados: {len(new_tickets)}")
        print_activation_skymail_checks(
            [check_ticket_skymail_type(ticket, skymail_client) for ticket in new_tickets]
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
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.interval < 1:
        raise SystemExit("--interval deve ser maior ou igual a 1")

    if args.once:
        print_activation_skymail_checks(check_activation_skymail_types())
        return

    monitor_activation_skymail_types(
        interval_seconds=args.interval,
        include_existing=args.include_existing,
    )


if __name__ == "__main__":
    main()
