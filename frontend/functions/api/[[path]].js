// /api/... 요청을 백엔드 Worker(myhome-api)로 그대로 넘겨요. Pages 설정의 서비스 바인딩 이름은 API 예요.
export const onRequest = ({ request, env }) => env.API.fetch(request)
