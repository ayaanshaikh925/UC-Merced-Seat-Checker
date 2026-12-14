import os
import random
import re
import string
import time

import requests

BASE_URL = "https://reg-prod.ec.ucmerced.edu/StudentRegistrationSsb/ssb"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36"
AJAX = {"X-Requested-With": "XMLHttpRequest","Accept": "application/json, text/javascript, */*; q=0.01"}
PAGE_SIZE = 500
TIMEOUT = 30


class SessionExpired(Exception):
    pass


class BannerClient:
    def __init__(self, term):
        self.term = term
        self.http = None  # a requests.Session once connected

    def reset(self):
        # forget the current session so the next search starts a new one
        self.http = None

    def _request(self, method, path, check=True, **kwargs):
        response = self.http.request(method, f"{BASE_URL}/{path}", timeout=TIMEOUT, **kwargs)
        if check:
            # turn 4xx/5xx replies into errors
            response.raise_for_status()
        return response

    # create http session with Banner course reg website
    def _start_session(self):
        # create new http session object
        self.http = requests.Session()
        self.http.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "en", "Cache-Control": "no-cache"})
        alphabet = string.ascii_lowercase + string.digits
        self.session_id = "".join(random.choices(alphabet, k=5)) + str(int(time.time() * 1000))

        page = self._request("GET", "term/termSelection?mode=search").text
        token = re.search(r'name="synchronizerToken"\s+content="([^"]+)"', page)
        if token:
            self.http.headers["X-Synchronizer-Token"] = token.group(1)

        self._request("POST", "term/search?mode=search", headers=AJAX, data={"term": self.term, "uniqueSessionId": self.session_id})
        self._request("GET", "classSearch/classSearch")

    def search_subject(self, subject):
        try:
            return self._search(subject)
        except (SessionExpired, requests.HTTPError):
            self.reset()
            return self._search(subject)

    def _search(self, subject):
        if self.http is None:
            self._start_session()
        self._request("POST", "classSearch/resetDataForm", check=False, headers=AJAX)

        sections = []
        while True:
            response = self._request(
                "GET", "searchResults/searchResults", headers=AJAX,
                params={"txt_subject": subject, "txt_term": self.term,
                        "uniqueSessionId": self.session_id,
                        "pageOffset": len(sections), "pageMaxSize": PAGE_SIZE,
                        "sortColumn": "subjectDescription", "sortDirection": "asc"})
            try:
                payload = response.json()
            except ValueError:
                raise SessionExpired("Got HTML instead of JSON - session expired")
            if not payload.get("success") or payload.get("data") is None:
                raise SessionExpired("Search returned no data")

            page = payload["data"]
            sections += page
            if not page or len(sections) >= (payload.get("totalCount") or 0):
                return sections
