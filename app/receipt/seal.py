import json, hashlib
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature

KEY = Path(__file__).parent.parent / "data" / "seal_key.pem"


def _key():
    if KEY.exists():
        return serialization.load_pem_private_key(KEY.read_bytes(), None)
    k = Ed25519PrivateKey.generate()
    KEY.write_bytes(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption()))
    return k


def canonical(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def seal(payload: dict):
    digest = hashlib.sha256(canonical(payload)).hexdigest()
    return digest, _key().sign(digest.encode()).hex()


def check(payload: dict, digest: str, sig: str) -> bool:
    if hashlib.sha256(canonical(payload)).hexdigest() != digest:
        return False
    try:
        _key().public_key().verify(bytes.fromhex(sig), digest.encode())
        return True
    except InvalidSignature:
        return False
