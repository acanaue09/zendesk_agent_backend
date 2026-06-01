from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from src.app.integrations.zendesk import ZendeskClient


def build_activation_open_ticket_report(
    client: ZendeskClient | None = None, now: datetime | None = None
) -> list[dict[str, Any]]:
    zendesk = client or ZendeskClient()
    reference_time = now or datetime.now(UTC)
    report = []

    for ticket in zendesk.search_open_activation_tickets():
        ticket_id = int(ticket["id"])
        opened_at = _find_open_status_started_at(
            zendesk.get_ticket_audits(ticket_id), ticket
        )
        first_contact = _find_first_contact(zendesk, ticket_id)

        report.append(
            {
                "ticket_id": ticket_id,
                "subject": ticket.get("subject", ""),
                "status": ticket.get("status", ""),
                "open_since": opened_at.isoformat(),
                "open_for": _human_duration(reference_time - opened_at),
                "first_contact": first_contact,
            }
        )

    return report


def format_activation_open_ticket_report(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "Nenhum chamado aberto encontrado na fila Ativação."

    lines = ["Chamados abertos na fila Ativação:"]
    for row in rows:
        lines.append(
            " | ".join(
                [
                    f"#{row['ticket_id']}",
                    row["subject"] or "Sem assunto",
                    f"aberto ha {row['open_for']}",
                    f"primeiro contato: {row['first_contact']}",
                ]
            )
        )

    return "\n".join(lines)


def main() -> None:
    print(format_activation_open_ticket_report(build_activation_open_ticket_report()))


def _find_open_status_started_at(
    audits: list[dict[str, Any]], ticket: dict[str, Any]
) -> datetime:
    for audit in reversed(audits):
        if _audit_sets_status_open(audit):
            return _parse_zendesk_datetime(audit["created_at"])

    return _parse_zendesk_datetime(ticket.get("updated_at") or ticket["created_at"])


def _audit_sets_status_open(audit: dict[str, Any]) -> bool:
    for event in audit.get("events", []):
        if (
            event.get("type") == "Change"
            and event.get("field_name") == "status"
            and event.get("value") == "open"
        ):
            return True
    return False


def _find_first_contact(zendesk: ZendeskClient, ticket_id: int) -> str:
    comments = zendesk.get_ticket_comments(ticket_id)
    if not comments:
        return "Não identificado"

    author_id = comments[0].get("author_id")
    if author_id is None:
        return "Não identificado"

    user = zendesk.get_user(int(author_id))
    return user.get("name") or user.get("email") or f"User {author_id}"


def _parse_zendesk_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def _human_duration(delta) -> str:
    total_seconds = max(0, int(delta.total_seconds()))
    days, remainder = divmod(total_seconds, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes = remainder // 60

    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes or not parts:
        parts.append(f"{minutes}min")

    return " ".join(parts)


if __name__ == "__main__":
    main()
