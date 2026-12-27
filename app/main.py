"""Secure supply chain demo service (stdlib only).

Endpoints: /healthz /readyz /metrics /verify
/verify mirrors the Kyverno admission rule for the live demo:
only signed images from the trusted registry are admitted.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

TRUSTED_PREFIX = "ghcr.io/subhasis0007/"
REQUESTS = {"admitted": 0, "denied": 0}


def verify(image, signed, provenance=True):
    reasons = []
    if not image.startswith(TRUSTED_PREFIX):
        reasons.append("untrusted registry/owner")
    if not signed:
        reasons.append("missing Cosign signature")
    if not provenance:
        reasons.append("missing SLSA provenance")
    admitted = not reasons
    return {
        "image": image,
        "decision": "ADMITTED" if admitted else "DENIED",
        "reasons": reasons or ["signature + provenance verified"],
        "policy": "kyverno/verify-image-signature",
    }


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type="application/json"):
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/healthz", "/readyz"):
            self._send(200, {"status": "ok", "service": "aks-secure-supply-chain"})
        elif parsed.path == "/metrics":
            text = "# HELP admission_decisions_total Admission decisions\n"
            for key, value in REQUESTS.items():
                text += f'admission_decisions_total{{decision="{key}"}} {value}\n'
            self._send(200, text, "text/plain")
        elif parsed.path == "/verify":
            q = parse_qs(parsed.query)
            result = verify(q.get("image", [""])[0], q.get("signed", ["false"])[0] == "true", q.get("provenance", ["true"])[0] == "true")
            REQUESTS["admitted" if result["decision"] == "ADMITTED" else "denied"] += 1
            self._send(200 if result["decision"] == "ADMITTED" else 403, result)
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
