import html
from datetime import datetime

REGISTER_URL = "https://reg-prod.ec.ucmerced.edu/StudentRegistrationSsb/ssb/registration"


def describe(sec):
    title = html.unescape(sec.get("courseTitle") or "")
    return (f"{sec.get('subject')} {sec.get('courseNumber')}-{sec.get('sequenceNumber')} "
            f"({sec.get('scheduleTypeDescription')}) {title} | CRN {sec.get('courseReferenceNumber')}")


def seat_line(sec):
    line = (f"{sec.get('seatsAvailable')} open of {sec.get('maximumEnrollment')} "
            f"(enrolled {sec.get('enrollment')})")
    if sec.get("waitCapacity"):
        line += f", waitlist {sec.get('waitCount')}/{sec.get('waitCapacity')}"
    return line


def format_change(sec, old, new):
    """old and new are (open seats, max seats) pairs."""
    parts = [f"{label} {before} -> {after}"
             for label, before, after in zip(("open seats", "max seats"), old, new)
             if before != after]
    return (f"CRN {sec.get('courseReferenceNumber')} {sec.get('subject')} "
            f"{sec.get('courseNumber')}-{sec.get('sequenceNumber')}: "
            f"{', '.join(parts)}  [{seat_line(sec)}]")


def build_alert(sec, term, reminder=False):
    prefix = "Still open" if reminder else "Seat open"
    subject = (f"{prefix}: {sec.get('subject')} {sec.get('courseNumber')} "
               f"CRN {sec.get('courseReferenceNumber')}")
    body = (f"A seat is open!\n\n"
            f"{describe(sec)}\n"
            f"Term: {sec.get('termDesc') or term}\n"
            f"Seats: {seat_line(sec)}\n\n"
            f"Register now: {REGISTER_URL}\n\n"
            f"Checked at {datetime.now():%Y-%m-%d %H:%M:%S}\n")
    return subject, body
