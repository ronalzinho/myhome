"""한국관광공사 TourAPI 호출. 키가 주소에 들어가므로 주소는 출력하지 않는다."""

import json
import urllib.error
import urllib.parse
import urllib.request

from app import config

BASE = "https://apis.data.go.kr/B551011"


class TourApiError(Exception):
    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


def call(operation: str, service: str = "KorService2", **params) -> list[dict]:
    query = {"serviceKey": config.TOUR_API_KEY, "MobileOS": "ETC", "MobileApp": "myhome", "_type": "json", **params}
    url = f"{BASE}/{service}/{operation}?{urllib.parse.urlencode(query)}"
    try:
        with urllib.request.urlopen(url, timeout=10) as res:
            data = json.loads(res.read().decode())
        body = data["response"]["body"]
        return body["items"]["item"] if body["items"] else []
    except urllib.error.HTTPError as error:
        raise TourApiError(f"{operation}: HTTP {error.code}", error.code) from None
    except (urllib.error.URLError, TimeoutError):
        raise TourApiError(f"{operation}: 연결 실패") from None
    except (ValueError, KeyError, TypeError):
        # 트래픽 초과나 키 오류는 JSON 대신 다른 모양으로 온다.
        raise TourApiError(f"{operation}: 응답을 읽지 못함 (키 또는 하루 사용량 확인)") from None
