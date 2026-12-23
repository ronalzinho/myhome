"""백엔드를 Cloudflare Worker(myhome-api)로 배포하고 비밀값을 올린다. 직접 실행하는 스크립트.

실행(프로젝트 폴더에서): backend/.venv/Scripts/python.exe backend/worker/deploy.py
비밀값은 backend/.env 에서 읽어 Cloudflare 로만 보내고 화면에는 출력하지 않는다.
--dry-run : 로그인·업로드 없이 묶음이 만들어지는지만 확인
"""

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND = HERE.parent
sys.path[:0] = [str(HERE), str(BACKEND)]
SECRETS = ("SUPABASE_URL", "SUPABASE_SECRET_KEY", "TOUR_API_KEY", "ADMIN_KEY", "HASH_SALT")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    from app import config
    from build import OUT  # import 하면 배포 폴더를 만든다

    uv = BACKEND / ".venv" / "Scripts" / "uv.exe"
    if not uv.exists():
        sys.exit("uv 가 없어요. backend/.venv/Scripts/python.exe -m pip install uv 를 먼저 실행해 주세요.")
    env = {**os.environ, "UV_LINK_MODE": "copy", "PYTHONUTF8": "1"}
    env.pop("VIRTUAL_ENV", None)

    def wrangler(*args, **options):
        return subprocess.run([str(uv), "run", "pywrangler", *args], cwd=OUT, env=env, **options)

    if "--dry-run" in sys.argv:
        sys.exit(wrangler("deploy", "--dry-run").returncode)

    missing = [name for name in SECRETS if not config.get(name)]
    if missing:
        sys.exit("backend/.env 에 값이 없어요: " + ", ".join(missing))

    who = wrangler("whoami", capture_output=True, text=True, encoding="utf-8", errors="replace")
    if "not authenticated" in who.stdout + who.stderr:
        print("\n브라우저가 열리면 Cloudflare 접근 허용(Allow)을 눌러 주세요.\n")
        if wrangler("login").returncode:
            sys.exit("로그인하지 못했어요.")
    if wrangler("deploy").returncode:
        sys.exit("배포하지 못했어요. 위 오류를 확인해 주세요.")
    values = json.dumps({name: config.get(name) for name in SECRETS})
    if wrangler("secret", "bulk", input=values, text=True, encoding="utf-8").returncode:
        sys.exit("비밀값을 올리지 못했어요.")
    print("\n끝났어요. Claude 에게 '배포했어'라고 알려 주세요.")


if __name__ == "__main__":
    main()
