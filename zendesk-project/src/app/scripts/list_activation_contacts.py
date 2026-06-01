from __future__ import annotations

import argparse
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Callable


if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from src.app.integrations.zendesk import ZendeskClient


CONTACT_PATTERN = re.compile(
    r"Contato principal/t[eé]cnico:\s*"
    r"(?:\r?\n)+\s*Nome:\s*(?P<name>[^\r\n]*)\s*"
    r"(?:\r?\n)+\s*Email:\s*(?P<email>[^\r\n]*)",
    re.IGNORECASE,
)
SKYMAIL_GB_PATTERN = re.compile(
    r"\bSkyMail\b.*?\b\d+\s*GB\b", re.IGNORECASE | re.DOTALL
)


@dataclass(frozen=True)
class ActivationContact:
    ticket_id: int
    name: str | None = None
    email: str | None = None

    @property
    def found(self) -> bool:
        return self.name is not None and self.email is not None


def extract_activation_contact(ticket_id: int, text: str) -> ActivationContact:
    match = CONTACT_PATTERN.search(text)
    if not match:
        return ActivationContact(ticket_id=ticket_id)

    return ActivationContact(
        ticket_id=ticket_id,
        name=match.group("name").strip(),
        email=match.group("email").strip(),
    )


def get_comment_text(comment: dict) -> str:
    return str(comment.get("plain_body") or comment.get("body") or "")


def has_skymail_gb(text: str) -> bool:
    return bool(SKYMAIL_GB_PATTERN.search(text))


def find_activation_contacts(
    client: ZendeskClient | None = None,
) -> list[ActivationContact]:
    zendesk = client or ZendeskClient()
    contacts: list[ActivationContact] = []

    for ticket in zendesk.search_open_activation_tickets():
        ticket_id = int(ticket["id"])
        texts = [str(ticket.get("description") or "")]
        texts.extend(
            get_comment_text(comment)
            for comment in zendesk.get_ticket_comments(ticket_id)
        )
        full_text = "\n".join(texts)

        if has_skymail_gb(full_text):
            contacts.append(extract_activation_contact(ticket_id, full_text))

    return contacts


def print_activation_contacts(contacts: list[ActivationContact]) -> None:
    print(f"Chamados encontrados: {len(contacts)}")

    for contact in contacts:
        print()
        print(f"Chamado: {contact.ticket_id}")
        print("Contato principal/técnico:")

        if contact.found:
            print(f"Nome: {contact.name}")
            print(f"Email: {contact.email}")
            continue

        print("não foi encontrado contato no chamado")


def monitor_activation_contacts(
    client: ZendeskClient | None = None,
    interval_seconds: int = 60,
    include_existing: bool = False,
    sleep: Callable[[int], None] = time.sleep,
    max_cycles: int | None = None,
) -> None:
    zendesk = client or ZendeskClient()
    current_contacts = find_activation_contacts(zendesk)
    seen_ticket_ids = {contact.ticket_id for contact in current_contacts}

    print("Monitorando novos chamados open na fila Ativação")
    print(f"Intervalo: {interval_seconds}s")
    print(f"Chamados já abertos no início: {len(seen_ticket_ids)}")

    if include_existing:
        print_activation_contacts(current_contacts)

    cycles = 0
    while max_cycles is None or cycles < max_cycles:
        cycles += 1
        sleep(interval_seconds)
        contacts = find_activation_contacts(zendesk)
        new_contacts = [
            contact for contact in contacts if contact.ticket_id not in seen_ticket_ids
        ]
        seen_ticket_ids.update(contact.ticket_id for contact in contacts)

        if not new_contacts:
            print("Nenhum novo chamado encontrado.")
            continue

        print()
        print(f"Novos chamados encontrados: {len(new_contacts)}")
        print_activation_contacts(new_contacts)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Lista ou monitora contatos principais/técnicos de chamados open da fila Ativação."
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
        help="Também imprime os chamados já abertos ao iniciar o monitor.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.interval < 1:
        raise SystemExit("--interval deve ser maior ou igual a 1")

    if args.once:
        print_activation_contacts(find_activation_contacts())
        return

    monitor_activation_contacts(
        interval_seconds=args.interval,
        include_existing=args.include_existing,
    )


if __name__ == "__main__":
    main()
