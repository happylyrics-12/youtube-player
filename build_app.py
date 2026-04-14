#!/usr/bin/env python3
"""
YouTube Player macOS 앱 빌드 스크립트
- PyInstaller로 dist/YouTube Player.app 생성 (덮어쓰기)
- 한글 경로 우회: /tmp/ytplayer_build 에서 빌드 후 결과를 원래 폴더로 복사
"""
import os
import sys
import shutil
import subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
BUILD_DIR = Path('/tmp/ytplayer_build')
REQUIRED_PACKAGES = ['PyQt5', 'PyQtWebEngine', 'yt-dlp', 'pyinstaller']


def main():
    print("=" * 50)
    print("🎬 YouTube Player macOS 앱 빌드")
    print("=" * 50)

    # 한글(비ASCII) 경로면 임시 디렉터리에서 빌드
    if any(ord(c) > 127 for c in str(SCRIPT_DIR)):
        print(f"⚠️  한글 경로 감지 → {BUILD_DIR} 에서 빌드 후 결과 복사")
        _build_via_tmpdir()
        return

    # ASCII 경로: 사전 조건 확인 후 현재 위치에서 빌드
    _check_deps()
    _build_inplace(SCRIPT_DIR)


def _check_deps():
    errors = []

    try:
        import PyQt5  # noqa: F401
        print("✅ PyQt5 확인")
    except ImportError:
        errors.append("PyQt5 없음 → pip install PyQt5")

    try:
        from PyQt5.QtWebEngineWidgets import QWebEngineView  # noqa: F401
        print("✅ PyQtWebEngine 확인")
    except ImportError:
        errors.append("PyQtWebEngine 없음 → pip install PyQtWebEngine")

    try:
        import yt_dlp  # noqa: F401
        print("✅ yt-dlp 확인")
    except ImportError:
        errors.append("yt-dlp 없음 → pip install yt-dlp")

    try:
        import PyInstaller  # noqa: F401
        print("✅ PyInstaller 확인")
    except ImportError:
        errors.append("PyInstaller 없음 → pip install pyinstaller")

    if errors:
        print("\n❌ 빌드 전 다음을 먼저 설치하세요:\n")
        for e in errors:
            print(f"  • {e}")
        sys.exit(1)

    print("✅ 사전 조건 모두 충족\n")


def _build_via_tmpdir():
    # 임시 빌드 디렉터리 준비
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    BUILD_DIR.mkdir(parents=True)

    # 필요한 파일 복사
    for name in ('youtube_final.py', 'YouTube Player.spec'):
        shutil.copy2(SCRIPT_DIR / name, BUILD_DIR / name)

    # 임시 venv 생성 및 패키지 설치
    venv_python = BUILD_DIR / '.venv' / 'bin' / 'python3'
    print("📦 임시 venv 생성 및 패키지 설치 중...")
    subprocess.check_call([sys.executable, '-m', 'venv', str(BUILD_DIR / '.venv')])
    subprocess.check_call([
        str(venv_python), '-m', 'pip', 'install', '-q', *REQUIRED_PACKAGES
    ])
    print("✅ 패키지 설치 완료\n")

    _build_inplace(BUILD_DIR, python=str(venv_python))

    # 결과물 원래 폴더로 복사
    src_dist = BUILD_DIR / 'dist'
    dst_dist = SCRIPT_DIR / 'dist'
    if dst_dist.exists():
        shutil.rmtree(dst_dist)
    shutil.copytree(src_dist, dst_dist)
    print(f"📁 결과물 복사 완료: {dst_dist}")


def _build_inplace(work_dir: Path, python: str = sys.executable):
    print("🔨 빌드 시작...")
    result = subprocess.run(
        [python, '-m', 'PyInstaller', '--clean', '--noconfirm', 'YouTube Player.spec'],
        cwd=str(work_dir),
    )

    if result.returncode == 0:
        app_path = SCRIPT_DIR / 'dist' / 'YouTube Player.app'
        print()
        print("=" * 50)
        print("✅ 빌드 성공!")
        print(f"📱 앱 위치: {app_path}")
        print()
        print("사용법:")
        print("  • Finder에서 dist 폴더 열기")
        print("  • 'YouTube Player.app' 더블클릭")
        print("  • 또는 Applications 폴더로 드래그")
        print("=" * 50)
    else:
        print("\n❌ 빌드 실패")
        sys.exit(1)


if __name__ == '__main__':
    main()
