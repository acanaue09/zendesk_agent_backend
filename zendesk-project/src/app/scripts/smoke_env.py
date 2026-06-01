from src.app.core.settings import settings


def main():
    missing = []

    if not settings.ZENDESK_BASE_URL.strip():
        missing.append("ZENDESK_BASE_URL")
    if not settings.ZENDESK_EMAIL.strip():
        missing.append("ZENDESK_EMAIL")
    if not settings.ZENDESK_API_TOKEN.strip():
        missing.append("ZENDESK_API_TOKEN")

    if missing:
        raise SystemExit("Missing env vars: " + ", ".join(missing))

    print("OK: env validado")


if __name__ == "__main__":
    main()
