import hashlib
import hmac
import os

from app import config


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}${digest.hex()}"


def check_password(password: str, stored: str) -> bool:
    salt, digest = stored.split("$")
    actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1)
    return hmac.compare_digest(actual.hex(), digest)


def visitor_hash(ip: str) -> str:
    """IP 원문은 저장하지 않고 salt 를 섞은 해시만 쓴다."""
    return hashlib.sha256(f"{config.HASH_SALT}|{ip}".encode()).hexdigest()
