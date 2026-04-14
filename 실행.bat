@echo off
chcp 65001 > nul
title YouTube 플레이어
echo.
echo ====================================
echo    🎬 YouTube 플레이어 시작
echo ====================================
echo.

cd /d "%~dp0"

:: Python 설치 확인
python --version > nul 2>&1
if errorlevel 1 (
    echo ❌ Python이 설치되지 않았습니다.
    echo    https://python.org 에서 Python을 다운로드하세요.
    pause
    exit /b 1
)

:: 필수 라이브러리 설치 확인 및 설치
echo 📦 필수 라이브러리 확인 중...
python -c "import PyQt5, PyQt5.QtWebEngineWidgets" 2>nul
if errorlevel 1 (
    echo ❌ 필수 라이브러리가 설치되지 않았습니다.
    echo 📦 자동으로 설치합니다...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo ❌ 라이브러리 설치 실패
        echo 수동 설치: pip install PyQt5 PyQtWebEngine
        pause
        exit /b 1
    )
    echo ✅ 라이브러리 설치 완료!
) else (
    echo ✅ 필수 라이브러리가 설치되어 있습니다.
)

echo.
echo 🚀 YouTube 플레이어를 시작합니다...
echo.

:: YouTube 플레이어 실행
python youtube_final.py

:: 오류 발생 시 대기
if errorlevel 1 (
    echo.
    echo ❌ 실행 중 오류가 발생했습니다.
    echo 문제 해결:
    echo 1. Python 3.6 이상 사용 확인
    echo 2. pip install PyQt5 PyQtWebEngine 실행
    echo 3. youtube_final.py 파일 존재 확인
    pause
)