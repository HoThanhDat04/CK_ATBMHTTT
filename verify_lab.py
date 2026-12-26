import http.client
import json
import socket
import ssl
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit


class ImageSources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources = []

    def handle_starttag(self, tag, attrs):
        source = dict(attrs).get("src")
        if tag == "img" and source:
            self.sources.append(source)


def main(ca_path):
    host = "localhost"
    https_port = 18443
    base_url = f"https://{host}:{https_port}"
    ctx = ssl.create_default_context(cafile=ca_path)
    redirect_connection = http.client.HTTPConnection(host, 18080, timeout=10)
    try:
        path = "/WebGoat?dt032=redirect"
        redirect_connection.request("GET", path)
        response = redirect_connection.getresponse()
        redirect = {"status": response.status, "location": response.getheader("Location")}
    finally:
        redirect_connection.close()
    if redirect != {"status": 308, "location": base_url + path}:
        raise RuntimeError(f"Unexpected HTTP redirect: {redirect}")

    with urllib.request.urlopen(base_url + "/WebGoat/", context=ctx, timeout=10) as response:
        if urlsplit(response.geturl())[:2] != urlsplit(base_url)[:2]:
            raise RuntimeError("WebGoat response left the lab HTTPS origin")
        webgoat = {
            "status": response.status,
            "path": urlsplit(response.geturl()).path,
            "hsts": response.headers.get("Strict-Transport-Security"),
        }
    if webgoat["status"] != 200 or webgoat["hsts"] != "max-age=31536000":
        raise RuntimeError(f"Unexpected WebGoat HTTPS response: {webgoat}")

    clean_url = base_url + "/dt032/clean"
    parser = ImageSources()
    with urllib.request.urlopen(clean_url, context=ctx, timeout=10) as response:
        parser.feed(response.read().decode("utf-8"))
    image_urls = [urljoin(clean_url, src) for src in parser.sources]
    if image_urls != [base_url + "/dt032/image.svg"]:
        raise RuntimeError(f"Unexpected image URLs: {image_urls}")
    with urllib.request.urlopen(image_urls[0], context=ctx, timeout=10) as response:
        image_status = response.status

    with socket.create_connection((host, https_port), timeout=10) as conn:
        with ctx.wrap_socket(conn, server_hostname=host) as tls:
            tls_version = tls.version()
    if tls_version not in {"TLSv1.2", "TLSv1.3"}:
        raise RuntimeError(f"Unexpected negotiated TLS version: {tls_version}")

    cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    ids = {case["id"] for case in cases}
    if len(cases) != 20 or len(ids) != 20:
        raise RuntimeError("Expected 20 distinct case IDs")
    return {
        "R01": redirect,
        "H01": webgoat,
        "M01": {"image_urls": image_urls, "image_status": image_status},
        "T01": {"negotiated": tls_version, "lab_ca_validated": True},
        "matrix": {
            split: sum(case["split"] == split for case in cases)
            for split in ("development", "evaluation")
        },
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python verify_lab.py path/to/lab-root.crt")
    print(json.dumps(main(sys.argv[1]), indent=2))


