import os
import time
import re
import hmac
import hashlib
import json
from typing import Optional, Tuple

################################################################################
def _extract_base64_portion(secret: str) -> str:

    """
    Input examples:
      "secret-token:whsec_production_AbCdEfGh...="
      "whsec_production_AbCdEfGh...="
      "AbCdEfGh...="   (already base64 part)

    Returns:
      "AbCdEfGh...="
    """
    if not secret:
        return ""

    s = secret.strip()

    # Drop optional "secret-token:" prefix
    if ":" in s:
        s = s.split(":", 1)[1].strip()

    # If it matches whsec_<env>_<payload>, return <payload>
    m = re.match(r"^whsec_[A-Za-z0-9]+_(.+)$", s)
    if m:
        return m.group(1)

    # Otherwise, if it still has underscores, take the last segment
    if "_" in s:
        return s.rsplit("_", 1)[-1]

    # Otherwise assume it's already the base64 portion
    return s


################################################################################
def _parse_mercury_signature_header(header_value: str) -> Optional[Tuple[int, str]]:
    """
    Parses: 't=<timestamp>,v1=<signature>' :contentReference[oaicite:4]{index=4}
    Returns (timestamp_int, signature_hex) or None if invalid.
    """
    if not header_value:
        return None

    parts = [p.strip() for p in header_value.split(",") if p.strip()]
    kv = {}
    for p in parts:
        if "=" not in p:
            continue
        k, v = p.split("=", 1)
        kv[k.strip()] = v.strip()

    if "t" not in kv or "v1" not in kv:
        return None

    try:
        ts = int(kv["t"])
    except ValueError:
        return None

    sig = kv["v1"]
    if not sig:
        return None

    return ts, sig


################################################################################
def verify_mercury_webhook(raw_body: bytes, header_value: str) -> bool:

    # Store the "secretKey" from the webhook endpoint config in an env var.
    # Docs note: use the base64 portion only. :contentReference[oaicite:1]{index=1}
    secret = os.environ['MERCURY_WEBHOOK_SECRET']

    # Optional: reject old timestamps to reduce replay risk (Mercury includes timestamp for replay protection).
    #  :contentReference[oaicite:2]{index=2}
    tolerance_seconds = 5 * 60

    parsed = _parse_mercury_signature_header(header_value)
    if not parsed:
        return False

    timestamp, received_sig_hex = parsed

    # Optional replay window
    now = int(time.time())
    if tolerance_seconds is not None and abs(now - timestamp) > tolerance_seconds:
        return False

    key_base64_portion = _extract_base64_portion(secret)
    if not key_base64_portion:
        return False

    # Signed payload is: "<timestamp>.<request_body>" :contentReference[oaicite:5]{index=5}
    signed_payload = str(timestamp).encode("utf-8") + b"." + raw_body

    computed_sig_hex = hmac.new(
        key_base64_portion.encode("utf-8"),
        signed_payload,
        hashlib.sha256
    ).hexdigest()

    # Constant-time compare
    return hmac.compare_digest(computed_sig_hex, received_sig_hex)


################################################################################
# This can be called from a FLASK route handler 
################################################################################
def verify_webhook_request(request):
    try:
        raw_body = request.get_data()  # IMPORTANT: raw bytes

        sig_header = request.headers.get("Mercury-Signature")  # :contentReference[oaicite:6]{index=6}
        if not verify_mercury_webhook(raw_body, sig_header):
            msg = "Signature verification failed"
            raise Exception(msg)
        
    except Exception as e:
        print(f"Mercury Webhook Error: {str(e)}")
        return None

    try:
        event = request.get_json()
        return event

    except Exception as e:
        print(f"Mercury Webhook Email Error: {str(e)}")
        return None

    
