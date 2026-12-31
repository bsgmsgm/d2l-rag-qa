from __future__ import annotations

import ssl

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def make_session() -> requests.Session:
    """Create a session that uses the operating system's trust store.

    The local Windows environment rejects the API certificate with certifi's
    bundled roots, while the system trust store accepts it.  Loading default
    certificates keeps HTTPS verification enabled without disabling TLS checks.
    """
    context = ssl.create_default_context()
    context.load_default_certs()

    retry = Retry(
        total=3,
        connect=3,
        read=3,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET", "POST"}),
    )
    session = requests.Session()
    adapter = HTTPAdapter(max_retries=retry)
    adapter.init_poolmanager(50, 50, ssl_context=context)
    session.mount("https://", adapter)
    session.headers.update(
        {
            "User-Agent": "d2l-course-qa/1.0 (educational project; contact: local)",
        }
    )
    return session
