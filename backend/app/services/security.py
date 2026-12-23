import hashlib
import hmac
import os

from app import config, runtime

# Workers 무료 요금제의 계산 시간 제한 때문에 너무 크게 잡지 않는다.
ITERATIONS = 30_000


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    return f"pbkdf2${ITERATIONS}${salt.hex()}${runtime.pbkdf2(password.encode(), salt, ITERATIONS)}"


def check_password(password: str, stored: str) -> bool:
    parts = stored.split("$")
    if parts[0] == "pbkdf2":
        actual = runtime.pbkdf2(password.encode(), bytes.fromhex(parts[2]), int(parts[1]))
        return hmac.compare_digest(actual, parts[3])
    # 예전 방식(scrypt)은 로컬 서버에서만 확인할 수 있다.
    if not hasattr(hashlib, "scrypt"):
        return False
    actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(parts[0]), n=2**14, r=8, p=1)
    return hmac.compare_digest(actual.hex(), parts[1])


def visitor_hash(ip: str) -> str:
    """IP 원문은 저장하지 않고 salt 를 섞은 해시만 쓴다."""
    return hashlib.sha256(f"{config.HASH_SALT}|{ip}".encode()).hexdigest()
