"""한국관광공사 TourAPI 호출. 키가 주소에 들어가므로 주소는 출력하지 않는다."""

import json
import urllib.parse

from app import config, runtime

BASE = "https://apis.data.go.kr/B551011"


class TourApiError(Exception):
    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


def call(operation: str, service: str = "KorService2", **params) -> list[dict]:
    query = {"serviceKey": config.TOUR_API_KEY, "MobileOS": "ETC", "MobileApp": "myhome", "_type": "json", **params}
    url = f"{BASE}/{service}/{operation}?{urllib.parse.urlencode(query)}"
    try:
        status, text, _ = runtime.http("GET", url, {"User-Agent": "myhome-backend"})
    except runtime.NetworkError:
        raise TourApiError(f"{operation}: 연결 실패") from None
    if status >= 400:
        raise TourApiError(f"{operation}: HTTP {status}", status)
    try:
        body = json.loads(text)["response"]["body"]
        return body["items"]["item"] if body["items"] else []
    except (ValueError, KeyError, TypeError):
        # 트래픽 초과나 키 오류는 JSON 대신 다른 모양으로 온다.
        raise TourApiError(f"{operation}: 응답을 읽지 못함 (키 또는 하루 사용량 확인)") from None
