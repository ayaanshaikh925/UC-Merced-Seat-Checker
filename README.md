# UC Merced Seat Monitor

Get an email when a seat opens in a full UC Merced class.

The monitor checks the public class search (`reg-prod.ec.ucmerced.edu`) every couple of
minutes for the CRNs you choose. No student login is needed. It only tells you about open
seats; you still register yourself.

```
[2026-11-04 12:00:01] Watching 10640 (CSE, term 202710) every 120s
[2026-11-04 12:00:01] Alerts to you@ucmerced.edu, every 15 min while open. Ctrl+C to stop.
  CSE 022-01 (Lecture) Introduction to Programming | CRN 10640
      0 open of 30 (enrolled 30)
[2026-11-04 14:37:12] CRN 10640 CSE 022-01: open seats 0 -> 1  [1 open of 30 (enrolled 29)]
[2026-11-04 14:37:12] *** Seat open for CRN 10640 - email sent to you@ucmerced.edu
```

## Quick start

You need Python 3.8 or newer and an email account that can send over SMTP.

```bash
git clone https://github.com/ayaanshaikh925/UC-Merced-Seat-Checker.git
cd UC-Merced-Seat-Checker
pip install -r requirements.txt
python -m seat_monitor --init-config    # creates config.json
# edit config.json, then:
python -m seat_monitor --test-email
python -m seat_monitor
```

Run these from the project folder. On macOS and Linux, you may need `python3` and `pip3`.
Stop the monitor with **Ctrl+C**.

### Gmail App Password

Gmail won't accept your normal password here.

1. Turn on [2-Step Verification](https://myaccount.google.com/signinoptions/two-step-verification).
2. Create an [App Password](https://myaccount.google.com/apppasswords) and copy the
   16-character code into `smtp_password`.

`config.json` holds that password in plain text. Don't commit or share it; add it to your
`.gitignore`.

## Configuration

```json
{
  "crns": ["10640", "10036"],
  "notify_email": "you@ucmerced.edu",
  "subject": "CSE",
  "term": "202710",
  "interval_seconds": 120,
  "email_every_minutes_while_open": 15,
  "smtp_user": "yourname@gmail.com",
  "smtp_password": "abcdefghijklmnop",
  "smtp_host": "smtp.gmail.com",
  "smtp_port": 587
}
```

| Setting | Meaning | If missing |
|---|---|---|
| `crns` | CRNs to watch, as a list or comma-separated text | Asks you |
| `notify_email` | Where alerts go | Asks you |
| `subject` | Subject code. All watched CRNs must share it | Asks, then `CSE` |
| `term` | Banner term code | `202710` (Spring 2027) |
| `interval_seconds` | Time between checks. Keep it at 60 or more | `120` |
| `email_every_minutes_while_open` | Repeat the alert every N minutes. `0` means once per opening | `0` |
| `smtp_user` | Sending account | Asks you |
| `smtp_password` | Password or App Password | Asks you |
| `smtp_host` | Mail server | `smtp.gmail.com` |
| `smtp_port` | `587` (STARTTLS) or `465` (SSL) | `587` |
| `smtp_from` | "From" address | Same as `smtp_user` |

The `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_HOST`, `SMTP_PORT` and `SMTP_FROM` environment
variables also work. Values in `config.json` take priority over them.

### Command-line options

These override `config.json` for one run.

| Option | Effect |
|---|---|
| `--crn 10640 10036` | CRNs to watch |
| `--email ADDRESS` | Address to notify |
| `--subject CSE` | Subject code |
| `--term 202710` | Term code |
| `--interval 120` | Seconds between checks |
| `--email-every 15` | Repeat the alert while a seat is open |
| `--config PATH` | Use another config file |
| `--init-config` | Write a template config and exit |
| `--test-email` | Send a test email and exit |
| `--once` | Check once and exit |
| `--verbose` | Print every check |

## Finding your codes

**CRN:** search for your subject in the
[class search](https://reg-prod.ec.ucmerced.edu/StudentRegistrationSsb/ssb/term/termSelection?mode=search).
Labs and discussions have their own CRNs.

**Term code:** open your browser's developer tools (F12), go to the **Network** tab, run a
class search, and look for `txt_term=` in the `searchResults` request.

## Project layout

```
seat_monitor/
├── __init__.py     marks the folder as a package
├── __main__.py     starting point
├── config.py       command line, config file and prompts
├── banner.py       session and class search requests
├── monitor.py      check loop and alert decisions
├── formatting.py   log and email text
└── emailer.py      SMTP sending
requirements.txt
```

## How it works

1. Loads the term selection page to get session cookies and a synchronizer token.
2. Sends the chosen term to the server.
3. Searches the subject and reads the JSON results, one page at a time.
4. Compares open and maximum seats with the previous check.

If the session expires, it starts a new one. After repeated failures it waits longer, up to
8 times the normal interval.

You get an email when a watched section has an open seat, including one that's already open
at startup. If it fills and opens again, you get a new alert.

## Running it continuously

The monitor only works while it's running, so keep the computer awake. On Linux or macOS,
this keeps it running after you close the terminal:

```bash
nohup python3 -u -m seat_monitor > monitor.log 2>&1 &
```

Put all your settings in `config.json` first, because a background process can't answer
prompts. On a cloud server, run `python3 -m seat_monitor --once` first to check that the
site doesn't block it.

## Troubleshooting

| Problem | What to check |
|---|---|
| `No module named seat_monitor` | Run the command from the folder that contains `seat_monitor/` |
| `No module named requests` | Run `pip install -r requirements.txt` with the same Python |
| Gmail rejects the login | Use an App Password with 2-Step Verification on |
| `CRN ... NOT FOUND` | Check the CRN, `subject` and `term` |
| `403 Client Error` or timeouts | The site may be down or blocking your network |
| No new output | Normal when seats haven't changed. Use `--verbose` to see each check |

## Disclaimer

This is an unofficial personal project, not affiliated with or endorsed by UC Merced. The
site can change and break it, so don't rely on it as your only way into a class. Watch only
the CRNs you need, stop it once you've registered, and follow UC Merced's acceptable-use
policies.