from config import get_settings
from emailer import send_email
from monitor import Monitor, log


def main():
    settings = get_settings()

    if settings.test_email:
        send_email(settings.smtp, settings.email,
                   "UC Merced seat monitor test", "Email alerts are working.")
        log(f"Test email sent to {settings.email}")
        return

    Monitor(settings).run()


try:
    main()
except KeyboardInterrupt:
    log("Stopped.")
