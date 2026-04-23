# 🎬 YouTube 내장 플레이어

PyQt5 기반 YouTube 영상 재생 애플리케이션입니다.

## ✨ 주요 기능

- **YouTube URL 직접 재생** - 내장 웹뷰로 YouTube 영상 시청
- **재생목록 관리** - URL 추가/삭제/전체삭제
- **자동재생** - 영상 종료 시 자동으로 다음 영상 재생
- **다양한 재생 모드**
  - 🔁 루프: 마지막 영상 후 첫 번째로 순환
  - 🔀 랜덤: 무작위 순서로 재생
  - 🔂 반복: 현재 영상 반복 재생
- **전체화면 지원** - F11 또는 버튼으로 전체화면 전환
- **키보드 단축키** - 스페이스바로 재생/일시정지
- **데이터 저장** - 재생목록 자동 저장

## 🚀 실행 방법

### 1. 자동 실행 (권장)

#### Windows
```bash
실행.bat
```

#### Mac/Linux
```bash
./run.sh
```

#### Python 스크립트
```bash
python run.py
```

### 2. 수동 실행

#### 1단계: 필수 라이브러리 설치
```bash
pip install -r requirements.txt
```

#### 2단계: 프로그램 실행
```bash
python youtube_final.py
```

## 📋 필수 요구사항

- **Python 3.6 이상**
- **PyQt5** - GUI 프레임워크
- **PyQtWebEngine** - 웹 브라우저 엔진

## 🎯 사용법

### 1. YouTube URL 추가
- 왼쪽 상단 입력창에 YouTube URL 입력
- "추가" 버튼 클릭 또는 Enter 키
- 지원 형식:
  - `https://www.youtube.com/watch?v=비디오ID`
  - `https://youtu.be/비디오ID`
  - `https://youtube.com/shorts/비디오ID`

### 2. 영상 재생
- 재생목록에서 원하는 영상 클릭
- 첫 번째 영상은 자동으로 재생됩니다

### 3. 재생 모드 설정
- **🔁 루프**: 재생목록을 반복 재생
- **🔀 랜덤**: 무작위 순서로 재생
- **🔂 반복**: 현재 영상만 반복
- **자동재생**: 영상 종료 시 다음 영상 자동 재생

### 4. 전체화면
- **F11** 키 또는 **🔳 전체화면** 버튼
- **ESC** 키로 전체화면 해제

### 5. 키보드 단축키
- **스페이스바**: 재생/일시정지
- **F11**: 전체화면 토글
- **ESC**: 전체화면 해제

## 📁 파일 구조

```
유튜브 재생 rev04/
├── youtube_final.py      # 메인 애플리케이션
├── youtube_favorites.json # 재생목록 데이터
├── requirements.txt      # 필수 라이브러리
├── run.py               # Python 실행 스크립트
├── run.sh               # Linux/Mac 실행 스크립트
├── 실행.bat              # Windows 배치 파일
└── README.md            # 사용법 가이드
```

## 🔧 문제 해결

### 실행되지 않을 때
1. Python 3.6 이상 설치 확인
2. 필수 라이브러리 설치: `pip install PyQt5 PyQtWebEngine`
3. 파일 권한 확인 (Mac/Linux): `chmod +x run.sh`

### 영상이 재생되지 않을 때
1. 인터넷 연결 확인
2. YouTube URL 형식 확인
3. 웹 브라우저에서 해당 영상 재생 가능 여부 확인

### 자동재생이 안 될 때
- 첫 영상 재생 후 한 번 클릭하면 이후 자동재생 됩니다
- 브라우저 정책상 사용자 상호작용 후 자동재생이 활성화됩니다

## 📝 업데이트 내역

- **Rev04**: 강력한 자동재생 시스템, 다중 재생 모드 지원
- 브라우저 자동재생 정책 우회
- 사용자 친화적 인터페이스
- 안정적인 영상 종료 감지

## 🛠️ 개발 정보

- **언어**: Python 3
- **GUI**: PyQt5
- **웹엔진**: QWebEngineView
- **API**: YouTube IFrame API
- **데이터**: JSON 형식으로 로컬 저장

## 👤 작성자

- **김용찬** (yckim0930@gmail.com)

## 📜 라이선스

Copyright (C) 2026 김용찬

이 프로젝트는 **GNU General Public License v3.0 (GPL-3.0)** 하에 배포됩니다.
자유롭게 사용·수정·재배포할 수 있으며, 2차 저작물도 동일하게 GPL v3로 공개해야 합니다.
자세한 내용은 [LICENSE](LICENSE) 파일을 참조하세요.

### 사용된 외부 라이브러리

- **PyQt5** (GPL v3) © Riverbank Computing
- **PyQtWebEngine** (GPL v3) © Riverbank Computing
- **yt-dlp** (Unlicense)

### 면책 고지

본 소프트웨어는 학습·개인용 목적으로 제공되며, 이용자는 YouTube의 서비스 약관(Terms of Service)을 준수할 책임이 있습니다. 작성자는 본 소프트웨어의 사용으로 인해 발생하는 어떠한 손해에 대해서도 책임지지 않습니다.