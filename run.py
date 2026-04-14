#!/usr/bin/env python3
"""
YouTube 플레이어 실행 스크립트
"""
import sys
import os
import subprocess

def check_dependencies():
    """필수 라이브러리 설치 확인"""
    try:
        import PyQt5
        import PyQt5.QtWebEngineWidgets
        print("✅ 필수 라이브러리가 설치되어 있습니다.")
        return True
    except ImportError as e:
        print(f"❌ 필수 라이브러리가 설치되지 않았습니다: {e}")
        return False

def install_dependencies():
    """필수 라이브러리 설치"""
    print("📦 필수 라이브러리를 설치합니다...")
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])
        print("✅ 라이브러리 설치 완료!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ 라이브러리 설치 실패: {e}")
        return False

def main():
    print("🎬 YouTube 플레이어 시작")
    print("=" * 50)
    
    # 현재 디렉토리를 스크립트 위치로 변경
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    # 라이브러리 확인
    if not check_dependencies():
        print("\n설치하시겠습니까? (y/n): ", end="")
        if input().lower() in ['y', 'yes', '예']:
            if not install_dependencies():
                print("❌ 설치 실패. 수동으로 설치해주세요:")
                print("pip install PyQt5 PyQtWebEngine")
                return
        else:
            print("❌ 필수 라이브러리가 없어 실행할 수 없습니다.")
            return
    
    # YouTube 플레이어 실행
    print("\n🚀 YouTube 플레이어를 시작합니다...")
    try:
        from youtube_final import main as youtube_main
        youtube_main()
    except Exception as e:
        print(f"❌ 실행 오류: {e}")
        print("\n문제 해결:")
        print("1. Python 3.6 이상 사용 확인")
        print("2. pip install PyQt5 PyQtWebEngine 실행")
        print("3. youtube_final.py 파일 존재 확인")

if __name__ == "__main__":
    main()