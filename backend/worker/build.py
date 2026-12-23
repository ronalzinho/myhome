"""Worker 배포 폴더를 만든다.

Cloudflare 파이썬 도구는 한글이 섞인 경로에서 실패해서, 영문 경로의 임시 폴더에 모아 둔다.
실행: python backend/worker/build.py  (출력된 폴더에서 `uv run pywrangler deploy`)
"""

import shutil
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(tempfile.gettempdir()) / "myhome-api-worker"

OUT.mkdir(exist_ok=True)
for name in ("wrangler.jsonc", "pyproject.toml"):
    shutil.copy2(HERE / name, OUT / name)
shutil.rmtree(OUT / "src", ignore_errors=True)
shutil.copytree(HERE / "src", OUT / "src", ignore=shutil.ignore_patterns("__pycache__", "app"))
shutil.copytree(HERE.parent / "app", OUT / "src" / "app", ignore=shutil.ignore_patterns("__pycache__"))
print(OUT)
