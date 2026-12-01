"""Start the web app. With WEB_TLS=self-signed, serve HTTPS with a throwaway certificate.

Default: plain HTTP on 8081, for a reverse proxy that terminates HTTPS (the Caddy
service in deploy/compose.yaml). Some hosting proxies instead open a TLS
connection to the VM port without checking the certificate; plain HTTP then
gets a 502. For those, WEB_TLS=self-signed serves HTTPS with a throwaway
certificate made at startup in /tmp.
"""
import os
import subprocess
import sys

import uvicorn

CERT_DIR = "/tmp/tls"


def self_signed() -> tuple[str, str]:
    os.makedirs(CERT_DIR, mode=0o700, exist_ok=True)
    key, cert = f"{CERT_DIR}/key.pem", f"{CERT_DIR}/cert.pem"
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "3650",
         "-subj", "/CN=studybuddy", "-keyout", key, "-out", cert],
        check=True, capture_output=True,
    )
    return key, cert


def main() -> None:
    mode = os.environ.get("WEB_TLS", "").strip().lower()
    opts = {}
    if mode == "self-signed":
        key, cert = self_signed()
        opts = {"ssl_keyfile": key, "ssl_certfile": cert}
    elif mode:
        sys.exit(f"WEB_TLS must be empty or 'self-signed', got {mode!r}")
    uvicorn.run("studybuddy.web:app", host="0.0.0.0", port=8081, server_header=False, **opts)


if __name__ == "__main__":
    main()
