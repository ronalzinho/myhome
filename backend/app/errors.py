class ApiError(Exception):
    """화면에 보여 줄 문장이 담긴 에러. 응답 모양은 {code, message}."""

    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message
