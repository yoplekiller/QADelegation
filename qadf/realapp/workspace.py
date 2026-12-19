"""작업 폴더 준비와 앱 서버.

원본 앱 폴더에는 아무것도 쓰지 않는다(세 앱 모두 git 이력이 없어서 되돌릴 수단이 없음).
- 작업 폴더: QADF_REALAPP_WORK(기본 ~/.qadf_realapp)/<KEY>/app — OneDrive 밖
- 원본을 복사하고 node_modules 만 연결(Windows junction / 그 외 symlink)
- 결함 패치(realapp/patches/<key>.diff)를 복사본에만 적용
- vite 캐시는 작업 폴더 전용 설정(vite.qadf.config.ts)으로 분리 → 원본 node_modules/.vite 를 건드리지 않음
- 원본 지문(fingerprint)과 패치 해시를 매니페스트에 남겨 결과가 어느 앱 버전에서 나왔는지 묶는다
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx

from .apps import AppSpec

WRAPPER = """// QADF 작업 폴더 전용(원본 앱에는 없음). 원본 설정 위에 캐시 위치·연결된 node_modules 접근만 더한다.
import base from "./vite.config";
import {{ mergeConfig }} from "vite";

export default mergeConfig(base, {{
  cacheDir: ".qadf-vite-cache",
  server: {{ fs: {{ allow: [".", {nm}] }} }},
}});
"""


TEXT_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".json", ".html", ".css", ".md", ".svg", ".txt"}


def work_root() -> Path:
    return Path(os.environ.get("QADF_REALAPP_WORK", Path.home() / ".qadf_realapp"))


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _copy_files(app: AppSpec) -> list[Path]:
    src = app.dir
    out = []
    for p in sorted(src.rglob("*")):
        rel = p.relative_to(src)
        if rel.parts and rel.parts[0] in app.copy_exclude:
            continue
        if p.is_file() and p.suffix != ".ait":
            out.append(rel)
    return out


def fingerprint(app: AppSpec) -> str:
    """원본 앱 소스 지문(복사 대상 파일 경로+내용). 줄끝(CRLF/LF) 차이는 무시."""
    h = hashlib.sha256()
    for rel in _copy_files(app):
        h.update(rel.as_posix().encode())
        h.update((app.dir / rel).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def patch_sha(app: AppSpec) -> str | None:
    return hashlib.sha256(app.patch.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16] \
        if app.patch.exists() else None


def _remove_link(p: Path) -> None:
    if os.path.lexists(p):
        try:
            os.unlink(p)        # symlink
        except OSError:
            os.rmdir(p)         # Windows junction: 대상은 지우지 않는다


def _link_dir(link: Path, target: Path) -> None:
    if sys.platform == "win32":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True,
                       capture_output=True)
    else:
        link.symlink_to(target, target_is_directory=True)


def prepare(app: AppSpec, force: bool = False) -> dict:
    """작업 폴더를 원본+패치 상태로 맞춘다. 지문이 같으면 다시 만들지 않는다."""
    fp, ps = fingerprint(app), patch_sha(app)
    dest = work_root() / app.key / "app"
    stamp_file = dest / ".qadf_stamp.json"
    stamp = {"fingerprint": fp, "patch_sha": ps, "source": str(app.dir)}
    if not force and stamp_file.exists() and json.loads(stamp_file.read_text(encoding="utf-8")) == stamp:
        return stamp | {"dir": str(dest), "reused": True}
    if dest.exists():
        _remove_link(dest / "node_modules")
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for rel in _copy_files(app):
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        if rel.suffix in TEXT_SUFFIXES:   # 줄끝 LF 로 통일(원본은 CRLF/LF 혼재) → 패치가 줄끝에 안 깨짐
            (dest / rel).write_bytes((app.dir / rel).read_bytes().replace(b"\r\n", b"\n"))
        else:
            shutil.copy2(app.dir / rel, dest / rel)
    if app.kind == "vite":
        nm = app.dir / "node_modules"
        if not nm.is_dir():
            raise RuntimeError(f"{app.dir} 에 node_modules 없음 — 원본 폴더에서 npm install 필요")
        _link_dir(dest / "node_modules", nm)
        (dest / "vite.qadf.config.ts").write_text(
            WRAPPER.format(nm=json.dumps(nm.as_posix())), encoding="utf-8")
    if ps:
        lf_patch = dest.parent / "patch.lf.diff"
        lf_patch.write_bytes(app.patch.read_bytes().replace(b"\r\n", b"\n"))
        r = subprocess.run(["git", "apply", "--whitespace=nowarn", str(lf_patch)], cwd=dest,
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"결함 패치 적용 실패(원본이 바뀌었을 수 있음): {r.stderr.strip()}")
    stamp_file.write_text(json.dumps(stamp, ensure_ascii=False), encoding="utf-8")
    return stamp | {"dir": str(dest), "reused": False}


class AppServer:
    """결함 스위치(VITE_QADF_FAULTS)를 켠 개발 서버. 변형마다 새로 띄운다."""

    def __init__(self, app: AppSpec, app_dir: Path, faults: list[str]):
        self.app, self.dir, self.faults = app, Path(app_dir), faults
        self.port = _free_port()
        self.proc = None

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def __enter__(self):
        env = os.environ.copy() | {"VITE_QADF_FAULTS": ",".join(self.faults), "BROWSER": "none"}
        if self.app.kind == "static":
            cmd = [sys.executable, "-m", "http.server", str(self.port), "--bind", "127.0.0.1"]
        else:
            cmd = ["node", str(self.dir / "node_modules" / "vite" / "bin" / "vite.js"),
                   "--config", "vite.qadf.config.ts", "--port", str(self.port), "--strictPort",
                   "--host", "127.0.0.1"]
        self.proc = subprocess.Popen(cmd, cwd=self.dir, env=env, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
        for _ in range(300):
            if self.proc.poll() is not None:
                break
            try:
                if httpx.get(self.url + "/", timeout=1).status_code == 200:
                    return self
            except httpx.TransportError:
                pass
            time.sleep(0.1)
        self.__exit__()
        raise RuntimeError(f"{self.app.key} 서버 기동 실패")

    def __exit__(self, *a):
        if self.proc and self.proc.poll() is None:
            if sys.platform == "win32":   # node 자식 프로세스까지 정리
                subprocess.run(["taskkill", "/PID", str(self.proc.pid), "/T", "/F"], capture_output=True)
            else:
                self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
