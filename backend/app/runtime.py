"""실행 환경 차이를 모은다. Cloudflare Workers(Pyodide)에는 소켓, 스레드, scrypt 가 없다."""

import hashlib
import sys
import urllib.error
import urllib.request

IS_WORKER = sys.platform == "emscripten"


class NetworkError(Exception):
    pass


def _js(value):
    from js import Object
    from pyodide.ffi import to_js

    return to_js(value, dict_converter=Object.fromEntries)


def http(method: str, url: str, headers: dict, body: bytes | None = None, timeout: int = 10):
    """(상태 코드, 본문 글자, Content-Range). 연결 실패는 NetworkError."""
    if IS_WORKER:
        from js import AbortSignal, fetch
        from pyodide.ffi import run_sync

        options = {"method": method, "headers": headers}
        if body is not None:
            options["body"] = body.decode()
        js_options = _js(options)
        js_options.signal = AbortSignal.timeout(timeout * 1000)
        try:
            res = run_sync(fetch(url, js_options))
            text = run_sync(res.text())
        except Exception:
            raise NetworkError from None
        content_range = res.headers.get("content-range")
        return res.status, text, content_range if isinstance(content_range, str) else ""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body, headers, method=method), timeout=timeout) as res:
            return res.status, res.read().decode(), res.headers.get("Content-Range", "")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode(errors="replace"), ""
    except (urllib.error.URLError, TimeoutError):
        raise NetworkError from None


def pbkdf2(password: bytes, salt: bytes, iterations: int) -> str:
    if not IS_WORKER:
        return hashlib.pbkdf2_hmac("sha256", password, salt, iterations).hex()
    from js import Uint8Array, crypto
    from pyodide.ffi import run_sync

    key = run_sync(crypto.subtle.importKey("raw", _js(password), "PBKDF2", False, _js(["deriveBits"])))
    params = {"name": "PBKDF2", "hash": "SHA-256", "salt": _js(salt), "iterations": iterations}
    return bytes(Uint8Array.new(run_sync(crypto.subtle.deriveBits(_js(params), key, 256))).to_py()).hex()
