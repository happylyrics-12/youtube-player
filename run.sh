#!/bin/bash

echo "======================================"
echo "    🎬 YouTube 플레이어 시작"
echo "======================================"
echo

# 스크립트 디렉토리로 이동
cd "$(dirname "$0")"

# Python 설치 확인
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    echo "❌ Python이 설치되지 않았습니다."
    echo "   Python 3.6 이상을 설치하세요."
    exit 1
fi

# Python 명령어 결정
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
else
    PYTHON_CMD="python"
fi

echo "📦 필수 라이브러리 확인 중..."

# 필수 라이브러리 확인
if ! $PYTHON_CMD -c "import PyQt5, PyQt5.QtWebEngineWidgets" 2>/dev/null; then
    echo "❌ 필수 라이브러리가 설치되지 않았습니다."
    echo "📦 자동으로 설치합니다..."
    
    if ! $PYTHON_CMD -m pip install -r requirements.txt; then
        echo "❌ 라이브러리 설치 실패"
        echo "수동 설치: pip install PyQt5 PyQtWebEngine"
        exit 1
    fi
    echo "✅ 라이브러리 설치 완료!"
else
    echo "✅ 필수 라이브러리가 설치되어 있습니다."
fi

echo
echo "🚀 YouTube 플레이어를 시작합니다..."
echo

# YouTube 플레이어 실행
$PYTHON_CMD youtube_final.py

# 오류 처리
if [ $? -ne 0 ]; then
    echo
    echo "❌ 실행 중 오류가 발생했습니다."
    echo "문제 해결:"
    echo "1. Python 3.6 이상 사용 확인"
    echo "2. pip install PyQt5 PyQtWebEngine 실행"
    echo "3. youtube_final.py 파일 존재 확인"
fi