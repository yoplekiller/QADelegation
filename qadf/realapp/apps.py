"""실제 앱 등록.

앱 소스는 공개 레포에 넣지 않는다(2026-12-19 사용자 결정). 경로는 환경변수
QADF_APP_DIR_<KEY> 로 받고, 없으면 바탕화면 옆 폴더를 기본값으로 쓴다.
결함은 realapp/patches/<key>.diff 하나로 관리한다: 원본 소스에 `import.meta.env.VITE_QADF_FAULTS`
스위치를 넣는 패치이고, 스위치가 꺼진 빌드는 원본과 같은 동작이어야 한다.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REALAPP_DIR = ROOT / "realapp"


@dataclass(frozen=True)
class AppSpec:
    key: str                 # EOLMA / OMIP / MGMK
    name: str
    default_dir: str         # 레포 기준 상대 경로(기본값)
    kind: str = "vite"       # vite | static(실행기 자체 테스트용)
    # 외부 요청 고정 응답: (URL glob, realapp/fixtures 아래 파일). 나머지 외부 요청은 전부 차단
    routes: tuple[tuple[str, str], ...] = ()
    geolocation: dict | None = None
    copy_exclude: tuple[str, ...] = field(default=(
        "node_modules", "dist", "test-results", "playwright-report", ".git", "docs"))

    @property
    def dir(self) -> Path:
        env = os.environ.get(f"QADF_APP_DIR_{self.key}")
        return Path(env) if env else (ROOT / self.default_dir).resolve()

    @property
    def patch(self) -> Path:
        return REALAPP_DIR / "patches" / f"{self.key.lower()}.diff"


SEOUL = {"latitude": 37.5665, "longitude": 126.9780}

APPS: dict[str, AppSpec] = {
    "EOLMA": AppSpec("EOLMA", "얼마까지", "../payday-budget"),
    "OMIP": AppSpec("OMIP", "오늘뭐입지", "../oneul-mwo-ipji",
                    routes=(("**/api.open-meteo.com/v1/forecast*", "omip_forecast.json"),
                            ("**/air-quality-api.open-meteo.com/**", "omip_air.json")),
                    geolocation=SEOUL),
    "MGMK": AppSpec("MGMK", "먹은만큼", "../meogeun-mankeum"),
}


def get_app(key: str) -> AppSpec:
    try:
        return APPS[key.upper()]
    except KeyError:
        raise SystemExit(f"알 수 없는 앱 {key!r}: {', '.join(APPS)}")
