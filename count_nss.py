import hashlib
from pathlib import Path
import re
import sys


def octal_bytes(block, attr):
    value = re.search(rf"(?m)^{attr} MULTILINE_OCTAL\n([\s\S]*?)\nEND$", block)
    if not value:
        raise ValueError(f"Missing {attr}")
    return bytes(int(digit, 8) for digit in re.findall(r"\\([0-7]{3})", value[1]))


def count(path):
    certificates = set()
    server_trust = set()
    content = path.read_text(encoding="utf-8")
    for block in re.split(r"(?m)(?=^CKA_CLASS )", content):
        if block.startswith("CKA_CLASS CK_OBJECT_CLASS CKO_CERTIFICATE\n"):
            certificates.add(hashlib.sha1(octal_bytes(block, "CKA_VALUE")).digest())
        elif "CKA_TRUST_SERVER_AUTH CK_TRUST CKT_NSS_TRUSTED_DELEGATOR" in block:
            server_trust.add(octal_bytes(block, "CKA_CERT_SHA1_HASH"))
    if not certificates or not server_trust or not server_trust.issubset(certificates):
        raise ValueError(f"Invalid certificate/trust pairing in {path}")
    print(f"{path.name}: certificates={len(certificates)}, server_trust={len(server_trust)}, "
          f"sha256={hashlib.sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python -B count_nss.py certdata1.txt [certdata2.txt ...]")
    for filename in sys.argv[1:]:
        count(Path(filename))
