#!/bin/bash

echo "🎬 YouTube 플레이어 macOS 앱 빌드"
echo "=================================="
echo

# 현재 디렉토리로 이동
cd "$(dirname "$0")"

# Python 버전 확인
echo "🐍 Python 버전 확인..."
python3 --version || { echo "❌ Python3가 설치되지 않았습니다"; exit 1; }

# 필수 패키지 확인 및 설치
echo "📦 패키지 설치 확인..."

# PyQt5 확인
if ! python3 -c "import PyQt5" 2>/dev/null; then
    echo "📦 PyQt5 설치 중..."
    pip3 install PyQt5 PyQtWebEngine
fi

# PyInstaller 확인 및 설치
if ! python3 -c "import PyInstaller" 2>/dev/null; then
    echo "📦 PyInstaller 설치 중..."
    pip3 install pyinstaller
fi

echo "✅ 필수 패키지 설치 완료"
echo

# 이전 빌드 정리
echo "🧹 이전 빌드 파일 정리..."
rm -rf build dist *.spec

# PyInstaller로 앱 빌드
echo "🔨 macOS 앱 빌드 시작..."
pyinstaller \
    --onefile \
    --windowed \
    --name="YouTube Player" \
    --add-data="youtube_favorites.json:." \
    --hidden-import=PyQt5.QtCore \
    --hidden-import=PyQt5.QtWidgets \
    --hidden-import=PyQt5.QtWebEngineWidgets \
    --hidden-import=PyQt5.QtWebChannel \
    --hidden-import=PyQt5.QtGui \
    --clean \
    youtube_final.py

# 빌드 결과 확인
if [ -d "dist/YouTube Player.app" ]; then
    echo
    echo "🎉 빌드 성공!"
    echo "📱 앱 위치: $(pwd)/dist/YouTube Player.app"
    echo
    echo "설치 방법:"
    echo "1. Finder에서 'dist' 폴더를 엽니다"
    echo "2. 'YouTube Player.app'을 Applications 폴더로 드래그합니다"
    echo "3. Launchpad에서 'YouTube Player'를 실행합니다"
    echo
    
    # 앱 크기 확인
    echo "📊 앱 정보:"
    ls -lh "dist/YouTube Player.app/Contents/MacOS/YouTube Player"
    echo
    
    # 자동으로 Finder에서 열기
    echo "📁 Finder에서 결과 폴더를 엽니다..."
    open dist/
    
else
    echo "❌ 빌드 실패"
    echo "로그를 확인하세요:"
    ls -la build/ 2>/dev/null || echo "build 폴더가 없습니다"
    echo
    echo "문제 해결:"
    echo "1. PyQt5가 올바르게 설치되었는지 확인: pip3 install PyQt5 PyQtWebEngine"
    echo "2. youtube_final.py가 정상 실행되는지 확인: python3 youtube_final.py"
    echo "3. 오류 메시지를 확인하세요"
fi

echo "완료!"