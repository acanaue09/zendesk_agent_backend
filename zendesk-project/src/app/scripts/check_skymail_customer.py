from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parents[3]))

from src.app.integrations.skymail import SkymailClient


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Consulta cliente Skymail sem expor credenciais."
    )
    parser.add_argument("customer_id", type=int)
    args = parser.parse_args()

    client = SkymailClient()
    customer = client.get_customer(args.customer_id)
    customer_type = client.identify_customer_type(customer)

    print("STATUS: OK")
    print(f"CLIENT_ID: {args.customer_id}")
    print(f"CLIENT_NAME: {customer.get('name', '')}")
    print(f"CLIENT_STATUS: {customer.get('client_status', '')}")
    print(f"CLIENT_TYPE_RAW: {customer.get('client_type', '')}")
    print(f"CLIENT_TYPE: {customer_type}")


if __name__ == "__main__":
    main()
