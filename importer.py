"""One fixed public document per explicit preview. No ticket or database access."""

import hashlib
from performance import measure
import http.client
import ipaddress
import os
import socket
import ssl
import time
from html.parser import HTMLParser
from threading import Lock

HOST = "support.apple.com"
CATALOG = {"101588": "Mac ja Wi-Fi", "102437": "Macin kamera"}
LIMIT = 1_000_000
LOCK = Lock()
PREVIEWS = {}


class Extract(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.tag = None
        self.started = False

    def handle_starttag(self, tag, attrs):
        if tag == "h1":
            self.started = True
        if self.started and tag in ("p", "h1", "h2"):
            self.tag = tag
            self.parts.append("")

    def handle_endtag(self, tag):
        if tag == self.tag:
            self.tag = None
        if tag in ("article", "main"):
            self.started = False

    def handle_data(self, data):
        if self.tag:
            self.parts[-1] += data


class PublicConnection(http.client.HTTPSConnection):
    def connect(self):
        # Connect to the checked address, retaining TLS verification of the hostname.
        addresses = socket.getaddrinfo(HOST, 443, type=socket.SOCK_STREAM)
        address = addresses[0][4][0]
        if not ipaddress.ip_address(address).is_global:
            raise OSError("Non-public address")
        with socket.create_connection((address, 443), timeout=7) as sock:
            self.sock = ssl.create_default_context().wrap_socket(
                sock, server_hostname=HOST
            )


def url(code):
    if not isinstance(code, str) or code not in CATALOG:
        raise ValueError()
    return f"https://{HOST}/fi-fi/{code}"


@measure("import")
def preview(code):
    source = url(code)
    if os.getenv("SUPPORT_WEB") != "1" or not LOCK.acquire(False):
        raise ValueError()
    try:
        conn = PublicConnection(HOST, timeout=7)
        try:
            conn.request(
                "GET",
                "/fi-fi/" + code,
                headers={"Accept": "text/html", "User-Agent": "LocalSupportReader/0.3"},
            )
            response = conn.getresponse()
            if (
                response.status != 200
                or response.headers.get_content_type() != "text/html"
            ):
                raise OSError()
            raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise OSError()
        finally:
            conn.close()
        parser = Extract()
        parser.feed(raw.decode("utf-8"))
        text = "\n".join(
            " ".join(part.split()) for part in parser.parts if part.strip()
        )[:3500]
        if len(text) < 80:
            raise ValueError()
        digest = hashlib.sha256(raw).hexdigest()
        PREVIEWS[code] = (digest, time.monotonic())
        return dict(text=text, url=source, digest=digest)
    except (OSError, http.client.HTTPException, IndexError) as error:
        raise ValueError() from error
    finally:
        LOCK.release()


def verified(code, digest):
    source = url(code)
    signature, stamp = PREVIEWS.get(code, (None, 0))
    if (
        os.getenv("SUPPORT_WEB") != "1"
        or not signature
        or signature != digest
        or time.monotonic() - stamp > 600
    ):
        raise ValueError()
    return source
