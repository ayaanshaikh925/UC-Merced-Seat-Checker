import argparse
import getpass
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config.json"

TEMPLATE = {
    "crns": ["10640"],
    "notify_email": "you@ucmerced.edu",
    "subject": "CSE",
    "term": "202710",
    "interval_seconds": 120,
    "email_every_minutes_while_open": 0,
    "smtp_user": "yourname@gmail.com",
    "smtp_password": "your 16-char app password",
    "smtp_host": "smtp.gmail.com",
    "smtp_port": 587,
}
PLACEHOLDERS = ("you@", "yourname@", "your 16")


@dataclass
class SmtpSettings:
    host: str
    port: int
    user: str
    password: str
    sender: str


@dataclass
class Settings:
    crns: List[str]
    email: str
    subject: str
    term: str
    interval: int
    email_every: float
    once: bool
    test_email: bool
    verbose: bool
    smtp: SmtpSettings


def parse_args():
    parser = argparse.ArgumentParser(
        prog="seat_monitor", description="Email me when a UC Merced class seat opens.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="JSON config file")
    parser.add_argument("--init-config", action="store_true", help="write a template config, then exit")
    parser.add_argument("--crn", nargs="+", help="CRN(s) to watch")
    parser.add_argument("--email", help="address to notify")
    parser.add_argument("--subject", help="subject code (default CSE)")
    parser.add_argument("--term", help="Banner term code (default 202710)")
    parser.add_argument("--interval", type=int, help="seconds between checks (default 120)")
    parser.add_argument("--email-every", type=float, help="repeat the email every N minutes while open")
    parser.add_argument("--once", action="store_true", help="check once and exit")
    parser.add_argument("--test-email", action="store_true", help="send a test email and exit")
    parser.add_argument("--verbose", action="store_true", help="print every check")
    return parser.parse_args()


def write_template(path):
    if path.exists():
        sys.exit(f"{path} already exists - edit it directly.")
    path.write_text(json.dumps(TEMPLATE, indent=2), encoding="utf-8")
    print(f"Wrote {path}. Fill it in, then run again.")


def load_file(path):
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"Could not read {path}: {e}")
    if not isinstance(data, dict):
        sys.exit(f"{path} must contain a JSON object {{ ... }}")
    return {k: v for k, v in data.items()
            if not (isinstance(v, str) and v.startswith(PLACEHOLDERS))}


def split_crns(value):
    #Accept a list, a number, or a string like "10640, 10036"
    if not isinstance(value, list):
        value = str(value or "").split(",")
    return sorted({str(c).strip() for c in value if str(c).strip()})


def require(value, question, ask=input):
    """Return value, or ask for it. Exit if the answer is empty."""
    value = value or ask(question).strip()
    if not value:
        sys.exit("That setting is required.")
    return value


def get_settings():
    args = parse_args()
    if args.init_config:
        write_template(args.config)
        sys.exit()
    cfg = load_file(args.config)
    env = os.environ.get

    crns = split_crns(args.crn or cfg.get("crns"))
    if not crns:
        crns = split_crns(require(None, "CRN(s) to watch (comma-separated): "))
    email = require(args.email or cfg.get("notify_email"), "Email address to notify: ")
    subject = args.subject or cfg.get("subject") or input("Subject code [CSE]: ").strip() or "CSE"

    user = require(cfg.get("smtp_user") or env("SMTP_USER"), "Sender email account: ")
    smtp = SmtpSettings(
        host=cfg.get("smtp_host") or env("SMTP_HOST", "smtp.gmail.com"),
        port=int(cfg.get("smtp_port") or env("SMTP_PORT", "587")),
        user=user,
        password=require(cfg.get("smtp_password") or env("SMTP_PASSWORD"),
                         "Sender app password: ", ask=getpass.getpass),
        sender=cfg.get("smtp_from") or env("SMTP_FROM") or user,
    )

    email_every = args.email_every
    if email_every is None:
        email_every = float(cfg.get("email_every_minutes_while_open") or 0)

    return Settings(
        crns=crns,
        email=email,
        subject=subject.upper(),
        term=args.term or str(cfg.get("term") or "202710"),
        interval=args.interval or int(cfg.get("interval_seconds") or 120),
        email_every=email_every,
        once=args.once,
        test_email=args.test_email,
        verbose=args.verbose,
        smtp=smtp,
    )
