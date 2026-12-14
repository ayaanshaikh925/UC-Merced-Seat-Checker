import random
import time
from datetime import datetime

from .banner import BannerClient
from .emailer import send_email
from .formatting import build_alert, describe, format_change, seat_line


def log(message):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}", flush=True)


class Monitor:
    def __init__(self, settings):
        self.settings = settings
        self.client = BannerClient(settings.term)
        self.last_seen = {}    # crn -> (open seats, max seats)
        self.last_alert = {}   # crn -> time of last email for the current opening
        self.missing = set()   # CRNs already reported as not found
        self.first_check = True

    def run(self):
        s = self.settings
        repeat = f"every {s.email_every:g} min while open" if s.email_every else "once per opening"
        log(f"Watching {', '.join(s.crns)} ({s.subject}, term {s.term}) every {s.interval}s")
        log(f"Alerts to {s.email}, {repeat}. Ctrl+C to stop.")

        failures = 0
        while True:
            try:
                self.check()
                if failures:
                    log(f"Connection restored after {failures} failed check(s).")
                failures = 0
            except Exception as e:  # keep running whatever goes wrong
                failures += 1
                self.client.reset()
                if failures == 1 or failures % 10 == 0 or s.verbose:
                    log(f"Check failed ({failures} in a row): {e}")

            if s.once:
                return
            # Wait longer after repeated failures, plus a little randomness.
            delay = s.interval * min(2 ** max(failures - 1, 0), 8)
            time.sleep(delay + random.uniform(0, min(15, delay * 0.2)))

    def check(self):
        sections = self.client.search_subject(self.settings.subject)
        by_crn = {sec.get("courseReferenceNumber"): sec for sec in sections}

        if self.first_check:
            self.list_courses(by_crn)
            self.first_check = False

        for crn in self.settings.crns:
            sec = by_crn.get(crn)
            if sec is None:
                self.handle_missing(crn)
            else:
                self.report_changes(crn, sec)
                self.alert_if_open(crn, sec)

    def list_courses(self, by_crn):
        for crn in self.settings.crns:
            sec = by_crn.get(crn)
            if sec:
                print(f"  {describe(sec)}\n      {seat_line(sec)}")
            else:
                print(f"  CRN {crn}: NOT FOUND - check the CRN and subject")
                self.missing.add(crn)

    def handle_missing(self, crn):
        if crn not in self.missing:
            log(f"CRN {crn} is no longer listed.")
            self.missing.add(crn)
        self.last_seen.pop(crn, None)

    def report_changes(self, crn, sec):
        current = (sec.get("seatsAvailable") or 0, sec.get("maximumEnrollment") or 0)
        previous = self.last_seen.get(crn)
        if crn in self.missing:
            log(f"CRN {crn} now appears: {describe(sec)}  [{seat_line(sec)}]")
            self.missing.discard(crn)
        elif previous is not None and previous != current:
            log(format_change(sec, previous, current))
        elif self.settings.verbose:
            log(f"{describe(sec)} -> {seat_line(sec)}")
        self.last_seen[crn] = current

    def alert_if_open(self, crn, sec):
        s = self.settings
        if (sec.get("seatsAvailable") or 0) <= 0:
            self.last_alert.pop(crn, None)  # the next opening gets a fresh alert
            return

        sent = self.last_alert.get(crn)
        if sent is not None and not (s.email_every and time.time() - sent >= s.email_every * 60):
            return

        subject, body = build_alert(sec, s.term, reminder=sent is not None)
        try:
            send_email(s.smtp, s.email, subject, body)
        except Exception as e:
            log(f"!!! Seat open for CRN {crn} but email failed: {e} (will retry)")
            return
        self.last_alert[crn] = time.time()
        log(f"*** Seat open for CRN {crn} - email sent to {s.email}")
