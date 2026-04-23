#!/usr/bin/env python3
# YouTube Player
# Copyright (C) 2026 김용찬 (yckim0930@gmail.com)
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version. See the LICENSE file for details.
import sys
import json
import os
import re
from PyQt5.QtCore import *
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *

try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEngineSettings, QWebEnginePage
    WEBENGINE_AVAILABLE = True
except ImportError:
    WEBENGINE_AVAILABLE = False
    print("⚠️ PyQtWebEngine이 설치되지 않았습니다: pip install PyQtWebEngine")

# YouTube watch 페이지의 UI 크롬을 모두 숨기고 플레이어만 화면 가득 표시
# MutationObserver로 YouTube SPA 갱신 후에도 유지
_HIDE_UI_JS = """
(function() {
    var css = `
        #masthead-container, tp-yt-app-drawer, #guide-wrapper,
        ytd-watch-flexy #secondary, ytd-watch-flexy #below,
        ytd-watch-metadata, #chat-container, ytd-miniplayer,
        ytd-popup-container { display: none !important; }

        html, body { margin:0; padding:0; overflow:hidden; background:#000; }
        #page-manager { margin-top:0 !important; }
        ytd-watch-flexy { overflow:hidden !important; }
        ytd-watch-flexy[flexy] #primary.ytd-watch-flexy {
            max-width:100vw !important; padding:0 !important; margin:0 !important;
        }
        ytd-player, #player-container, #player-container-inner,
        #player-container-outer, #movie_player {
            width:100vw !important; height:100vh !important;
            max-width:none !important; max-height:none !important;
            position:fixed !important; top:0 !important; left:0 !important;
            z-index:9999 !important; padding:0 !important; margin:0 !important;
        }
    `;

    function inject() {
        if (document.getElementById('_yp_s')) return;
        var s = document.createElement('style');
        s.id = '_yp_s';
        s.textContent = css;
        (document.head || document.documentElement).appendChild(s);
    }

    inject();
    [300, 800, 1500, 3000].forEach(function(t){ setTimeout(inject, t); });

    var obs = new MutationObserver(inject);
    obs.observe(document.documentElement, {childList: true, subtree: false});
})();
"""

# watch 페이지 <video> 종료 감지
# MutationObserver로 YouTube가 <video>를 교체해도 리스너 유지
_END_DETECT_JS = """
(function() {
    function attachToVideo(v) {
        if (v._ypAttached) return;
        v._ypAttached = true;
        if (v.paused) v.play().catch(function(){});
        v.addEventListener('ended', function() {
            window.location.href = 'ytbridge://ended';
        });
    }

    function scanAndAttach() {
        document.querySelectorAll('video').forEach(attachToVideo);
    }

    scanAndAttach();

    // YouTube SPA가 <video> 요소를 새로 만들 때도 즉시 감지
    var obs = new MutationObserver(function(mutations) {
        mutations.forEach(function(m) {
            m.addedNodes.forEach(function(n) {
                if (n.nodeName === 'VIDEO') attachToVideo(n);
                if (n.querySelectorAll) n.querySelectorAll('video').forEach(attachToVideo);
            });
        });
    });
    obs.observe(document.documentElement, {childList: true, subtree: true});

    [500, 1500, 3000].forEach(function(t){ setTimeout(scanAndAttach, t); });
})();
"""

# 재생/일시정지 토글
_TOGGLE_PAUSE_JS = """
(function() {
    var v = document.querySelector('video');
    if (v) { if (v.paused) v.play(); else v.pause(); }
})();
"""

# YouTube 플레이어 전체화면 토글
# 플레이어(#movie_player) 기준으로 requestFullscreen 호출하면
# QWebEnginePage.fullScreenRequested 시그널이 발생한다.
_TOGGLE_YT_FS_JS = """
(function() {
    var el = document.querySelector('#movie_player')
          || document.querySelector('video');
    if (!el) return;
    var exit = document.exitFullscreen
            || document.webkitExitFullscreen;
    var req  = el.requestFullscreen
            || el.webkitRequestFullscreen;
    if (document.fullscreenElement || document.webkitFullscreenElement) {
        if (exit) exit.call(document);
    } else {
        if (req) req.call(el);
    }
})();
"""


class _YTPage(QWebEnginePage):
    """
    ytbridge:// → 영상 종료 신호
    YouTube 자체 자동재생 이동도 가로채서 영상 종료로 처리
    """
    sig_ended = pyqtSignal()
    sig_ready = pyqtSignal()
    sig_fullscreen = pyqtSignal(bool)  # True=enter, False=exit

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._playing_id = ''   # 현재 재생 중인 video_id
        self._intended_id = ''  # play()에서 명시적으로 요청한 video_id
        self.fullScreenRequested.connect(self._on_fullscreen_requested)

    def _on_fullscreen_requested(self, request):
        # HTML5 requestFullscreen()을 수락하고 Qt 창에 상태 전파
        request.accept()
        self.sig_fullscreen.emit(request.toggleOn())

    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        # ytbridge:// 는 차단 + 종료 신호
        if url.scheme() == 'ytbridge':
            if url.host() == 'ended':
                self.sig_ended.emit()
            return False
        return super().acceptNavigationRequest(url, nav_type, is_main_frame)


class YouTubeWebWidget(QWebEngineView):
    """YouTube watch 페이지 로드 + CSS로 UI 숨김 → 플레이어만 풀스크린"""

    def __init__(self, parent=None):
        super().__init__(parent)

        if not WEBENGINE_AVAILABLE:
            return

        self._page = _YTPage(self)
        self.setPage(self._page)

        class _Bridge(QObject):
            sig_ended = pyqtSignal()
            sig_ready = pyqtSignal()
            sig_error = pyqtSignal(str)
            sig_fullscreen = pyqtSignal(bool)
        self.bridge = _Bridge()
        self._page.sig_ended.connect(self.bridge.sig_ended)
        self._page.sig_ready.connect(self.bridge.sig_ready)
        self._page.sig_fullscreen.connect(self.bridge.sig_fullscreen)

        s = self.settings()
        s.setAttribute(QWebEngineSettings.JavascriptEnabled, True)
        s.setAttribute(QWebEngineSettings.PluginsEnabled, True)
        s.setAttribute(QWebEngineSettings.LocalStorageEnabled, True)
        s.setAttribute(QWebEngineSettings.FullScreenSupportEnabled, True)
        try:
            s.setAttribute(QWebEngineSettings.PlaybackRequiresUserGesture, False)
        except AttributeError:
            pass

        _CHROME_UA = (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
        self._page.profile().setHttpUserAgent(_CHROME_UA)

        self.loadFinished.connect(self._on_load_finished)
        self.urlChanged.connect(self._on_url_changed)

    def play(self, video_id: str):
        print(f"[PLAY] play() called: {video_id}")
        self._page._intended_id = video_id
        self._page._playing_id = ''  # 로딩 중 표시
        url = QUrl(f"https://www.youtube.com/watch?v={video_id}&autoplay=1")
        self.load(url)

    def _on_url_changed(self, url):
        """urlChanged: history.pushState 포함 모든 URL 변경 감지
        acceptNavigationRequest는 SPA 이동을 잡지 못하므로 여기서 처리"""
        vid = QUrlQuery(url).queryItemValue('v')
        playing = self._page._playing_id
        intended = self._page._intended_id
        print(f"[URL] urlChanged v={vid} playing={playing} intended={intended}")

        if vid and playing and vid != playing and vid != intended:
            # YouTube SPA가 다른 영상으로 이동함 → 영상 종료로 처리
            print(f"[URL] YouTube 자동이동 감지 → sig_ended")
            self._page._playing_id = ''  # 중복 방지
            self._page.sig_ended.emit()

    def _on_load_finished(self, ok: bool):
        loaded_id = QUrlQuery(self.url()).queryItemValue('v')
        print(f"[LOAD] loadFinished ok={ok} v={loaded_id}")
        if ok and loaded_id:
            self._page._playing_id = loaded_id
            self._page.runJavaScript(_HIDE_UI_JS)
            self._page.runJavaScript(_END_DETECT_JS)
            self.bridge.sig_ready.emit()

    def toggle_pause(self):
        self._page.runJavaScript(_TOGGLE_PAUSE_JS)

    def request_fullscreen_toggle(self):
        """플레이어에 HTML5 fullscreen 토글 요청. page.fullScreenRequested가 발생."""
        self._page.runJavaScript(_TOGGLE_YT_FS_JS)


class YouTubePlayer(QMainWindow):
    video_ended_signal = pyqtSignal()
    video_ready_signal = pyqtSignal()
    playback_error_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("YouTube 플레이어")
        self.setGeometry(100, 100, 1400, 800)

        self.favorites = []
        self.current_index = 0

        home_dir = os.path.expanduser("~")
        self.data_file = os.path.join(home_dir, "youtube_favorites.json")
        print(f"데이터 파일 경로: {self.data_file}")

        self.loop_mode = False
        self.shuffle_mode = False
        self.repeat_mode = False

        self.video_ended_signal.connect(self.on_video_ended)
        self.video_ready_signal.connect(self._on_video_ready)
        self.playback_error_signal.connect(self.on_playback_error)

        self.setup_ui()
        self.load_favorites()
        self.setup_shortcuts()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(2)

        left_panel = self.create_left_panel()
        main_layout.addWidget(left_panel, 1)

        right_panel = self.create_right_panel()
        main_layout.addWidget(right_panel, 4)

    def create_left_panel(self):
        panel = QWidget()
        panel.setObjectName("left_panel")
        self.left_panel_widget = panel
        panel.setMaximumWidth(400)
        layout = QVBoxLayout(panel)

        title = QLabel("📺 YouTube 재생목록")
        title.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
                background-color: #f0f0f0;
                border-radius: 5px;
            }
        """)
        layout.addWidget(title)

        input_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("YouTube URL 입력...")
        self.url_input.returnPressed.connect(self.add_url)
        input_layout.addWidget(self.url_input)

        add_btn = QPushButton("추가")
        add_btn.clicked.connect(self.add_url)
        add_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 5px 15px;
                border-radius: 3px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #45a049; }
        """)
        input_layout.addWidget(add_btn)
        layout.addLayout(input_layout)

        btn_layout = QHBoxLayout()

        delete_btn = QPushButton("🗑️ 삭제")
        delete_btn.clicked.connect(self.delete_selected)
        btn_layout.addWidget(delete_btn)

        clear_btn = QPushButton("🧹 전체삭제")
        clear_btn.clicked.connect(self.clear_all)
        btn_layout.addWidget(clear_btn)

        fullscreen_btn = QPushButton("🔳 전체화면")
        fullscreen_btn.clicked.connect(self.toggle_fullscreen)
        btn_layout.addWidget(fullscreen_btn)

        layout.addLayout(btn_layout)

        self.playlist = QListWidget()
        self.playlist.setStyleSheet("""
            QListWidget {
                font-size: 14px;
                border: 1px solid #ddd;
                border-radius: 5px;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #eee;
            }
            QListWidget::item:hover { background-color: #e3f2fd; }
            QListWidget::item:selected {
                background-color: #2196F3;
                color: white;
            }
        """)
        self.playlist.itemClicked.connect(self.on_playlist_click)
        self.playlist.setContextMenuPolicy(Qt.CustomContextMenu)
        self.playlist.customContextMenuRequested.connect(self.show_playlist_context_menu)
        layout.addWidget(self.playlist)

        self.autoplay_checkbox = QCheckBox("🔁 자동재생 (영상 끝나면 다음 재생)")
        self.autoplay_checkbox.setChecked(True)
        self.autoplay_checkbox.setStyleSheet("""
            QCheckBox {
                font-size: 14px;
                padding: 10px;
                font-weight: bold;
            }
        """)
        layout.addWidget(self.autoplay_checkbox)

        mode_layout = QHBoxLayout()

        self.loop_btn = QPushButton("🔁 루프")
        self.loop_btn.setCheckable(True)
        self.loop_btn.clicked.connect(self.toggle_loop_mode)
        self.loop_btn.setStyleSheet("""
            QPushButton {
                padding: 5px 10px;
                border: 1px solid #ccc;
                border-radius: 3px;
                background-color: white;
            }
            QPushButton:checked { background-color: #4CAF50; color: white; }
        """)
        mode_layout.addWidget(self.loop_btn)

        self.shuffle_btn = QPushButton("🔀 랜덤")
        self.shuffle_btn.setCheckable(True)
        self.shuffle_btn.clicked.connect(self.toggle_shuffle_mode)
        self.shuffle_btn.setStyleSheet("""
            QPushButton {
                padding: 5px 10px;
                border: 1px solid #ccc;
                border-radius: 3px;
                background-color: white;
            }
            QPushButton:checked { background-color: #FF9800; color: white; }
        """)
        mode_layout.addWidget(self.shuffle_btn)

        self.repeat_btn = QPushButton("🔂 반복")
        self.repeat_btn.setCheckable(True)
        self.repeat_btn.clicked.connect(self.toggle_repeat_mode)
        self.repeat_btn.setStyleSheet("""
            QPushButton {
                padding: 5px 10px;
                border: 1px solid #ccc;
                border-radius: 3px;
                background-color: white;
            }
            QPushButton:checked { background-color: #2196F3; color: white; }
        """)
        mode_layout.addWidget(self.repeat_btn)

        layout.addLayout(mode_layout)

        return panel

    def create_right_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.current_title = QLabel("YouTube 영상을 선택하세요")
        self.current_title.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                padding: 5px 10px;
                background-color: #333;
                color: white;
                margin: 0px;
            }
        """)
        self.current_title.setMaximumHeight(25)
        layout.addWidget(self.current_title)

        if WEBENGINE_AVAILABLE:
            self.web_widget = YouTubeWebWidget()
            self.web_widget.bridge.sig_ended.connect(self.video_ended_signal)
            self.web_widget.bridge.sig_ready.connect(self.video_ready_signal)
            self.web_widget.bridge.sig_error.connect(self.playback_error_signal)
            self.web_widget.bridge.sig_fullscreen.connect(self._on_page_fullscreen)
            layout.addWidget(self.web_widget, 1)
        else:
            err = QLabel("⚠️ PyQtWebEngine 미설치\n\npip install PyQtWebEngine")
            err.setAlignment(Qt.AlignCenter)
            err.setStyleSheet("color: red; font-size: 16px; background: black;")
            layout.addWidget(err, 1)

        return panel

    def _on_video_ready(self):
        """IFrame API 플레이어 준비 완료 — 제목 업데이트"""
        if self.favorites and 0 <= self.current_index < len(self.favorites):
            title = self.favorites[self.current_index]["title"]
            self.current_title.setText(f"🎬 {title}")

    def setup_shortcuts(self):
        esc = QShortcut(QKeySequence(Qt.Key_Escape), self)
        esc.activated.connect(self.exit_fullscreen)

        f11 = QShortcut(QKeySequence(Qt.Key_F11), self)
        f11.activated.connect(self.toggle_fullscreen)

        space = QShortcut(QKeySequence(Qt.Key_Space), self)
        space.activated.connect(self.toggle_play_pause)

    def toggle_fullscreen(self):
        """버튼/F11 공통 진입점. YouTube 플레이어에 HTML5 fullscreen 토글을 요청한다.
        실제 창 전환은 page.fullScreenRequested → _on_page_fullscreen에서 처리."""
        if WEBENGINE_AVAILABLE and hasattr(self, "web_widget"):
            self.web_widget.request_fullscreen_toggle()
        else:
            # 웹뷰가 없을 때의 폴백: Qt 창만 토글
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()

    def _on_page_fullscreen(self, enter: bool):
        """QWebEnginePage.fullScreenRequested 수락 후 호출됨."""
        if enter:
            self.showFullScreen()
            if hasattr(self, "left_panel_widget"):
                self.left_panel_widget.hide()
        else:
            if self.isFullScreen():
                self.showNormal()
            if hasattr(self, "left_panel_widget"):
                self.left_panel_widget.show()

    def exit_fullscreen(self):
        """ESC 단축키 전용 — YouTube에 exit 요청을 보내 정상 경로로 빠져나옴."""
        if not self.isFullScreen():
            return
        if WEBENGINE_AVAILABLE and hasattr(self, "web_widget"):
            self.web_widget.request_fullscreen_toggle()
        else:
            self.showNormal()
            if hasattr(self, "left_panel_widget"):
                self.left_panel_widget.show()

    def toggle_play_pause(self):
        if WEBENGINE_AVAILABLE and hasattr(self, 'web_widget'):
            self.web_widget.toggle_pause()

    # ── 재생목록 관리 ──────────────────────────────────────────

    def extract_video_id(self, url):
        url = url.strip()
        if not url.startswith(("http://", "https://")):
            if "youtube.com" in url or "youtu.be" in url:
                url = "https://" + url
            else:
                return None

        patterns = [
            r'(?:https?://)?(?:www\.)?youtube\.com/watch\?.*v=([a-zA-Z0-9_-]{11})',
            r'(?:https?://)?(?:www\.)?youtu\.be/([a-zA-Z0-9_-]{11})',
            r'(?:https?://)?(?:www\.)?youtube\.com/embed/([a-zA-Z0-9_-]{11})',
            r'(?:https?://)?(?:www\.)?youtube\.com/live/([a-zA-Z0-9_-]{11})',
            r'(?:https?://)?(?:www\.)?youtube\.com/shorts/([a-zA-Z0-9_-]{11})',
            r'(?:https?://)?m\.youtube\.com/watch\?.*v=([a-zA-Z0-9_-]{11})',
            r'(?:https?://)?m\.youtube\.com/shorts/([a-zA-Z0-9_-]{11})',
            r'v=([a-zA-Z0-9_-]{11})',
        ]
        for pattern in patterns:
            match = re.search(pattern, url, re.IGNORECASE)
            if match:
                return match.group(1)
        return None

    def add_url(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "오류", "URL을 입력해주세요!")
            return

        video_id = self.extract_video_id(url)
        if not video_id:
            QMessageBox.warning(
                self, "오류",
                f"올바른 YouTube URL이 아닙니다!\n\n입력: {url}\n\n"
                "지원 형식:\n"
                "• https://www.youtube.com/watch?v=...\n"
                "• https://youtu.be/...\n"
                "• https://youtube.com/shorts/..."
            )
            return

        for video in self.favorites:
            if video["video_id"] == video_id:
                QMessageBox.information(self, "알림", "이미 추가된 영상입니다!")
                return

        title = self.get_youtube_title(url, video_id)
        video_data = {
            "title": title,
            "video_id": video_id,
            "url": f"https://www.youtube.com/watch?v={video_id}",
        }
        self.favorites.append(video_data)
        self.save_favorites()
        self.update_playlist()
        self.url_input.clear()

        if len(self.favorites) == 1:
            self.current_index = 0
            self.play_video()

    def get_youtube_title(self, url, video_id):
        try:
            import urllib.request
            api_url = f"https://www.youtube.com/oembed?url={url}&format=json"
            with urllib.request.urlopen(api_url, timeout=10) as response:
                data = json.loads(response.read().decode())
                return data.get("title", f"YouTube 영상 ({video_id})")
        except Exception as e:
            print(f"제목 추출 실패: {e}")
            return f"YouTube 영상 ({video_id})"

    def show_playlist_context_menu(self, pos):
        item = self.playlist.itemAt(pos)
        if item is None:
            return
        row = self.playlist.row(item)
        from PyQt5.QtWidgets import QMenu
        menu = QMenu(self)
        delete_action = menu.addAction("삭제")
        action = menu.exec_(self.playlist.viewport().mapToGlobal(pos))
        if action == delete_action:
            del self.favorites[row]
            self.save_favorites()
            if self.current_index >= len(self.favorites):
                self.current_index = max(0, len(self.favorites) - 1)
            self.update_playlist()

    def delete_selected(self):
        current_row = self.playlist.currentRow()
        if current_row >= 0:
            del self.favorites[current_row]
            self.save_favorites()
            self.update_playlist()

    def clear_all(self):
        reply = QMessageBox.question(
            self, "확인", "모든 영상을 삭제하시겠습니까?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.favorites = []
            self.save_favorites()
            self.update_playlist()
            self.current_title.setText("YouTube 영상을 선택하세요")
            if WEBENGINE_AVAILABLE and hasattr(self, 'web_widget'):
                self.web_widget.setHtml("<body style='background:black'></body>")

    def update_playlist(self):
        self.playlist.clear()
        for i, video in enumerate(self.favorites):
            if i == self.current_index:
                item_text = f"▶ {i+1}. {video['title']}"
                item = QListWidgetItem(item_text)
                item.setBackground(QColor("#e3f2fd"))
                font = item.font()
                font.setBold(True)
                item.setFont(font)
            else:
                item_text = f"   {i+1}. {video['title']}"
                item = QListWidgetItem(item_text)
            self.playlist.addItem(item)

    def on_playlist_click(self, item):
        self.current_index = self.playlist.row(item)
        self.play_video()

    # ── 재생 제어 ───────────────────────────────────────────────

    def play_video(self):
        if not self.favorites or not WEBENGINE_AVAILABLE:
            return

        if self.current_index >= len(self.favorites):
            self.current_index = 0

        video = self.favorites[self.current_index]
        self.current_title.setText(f"⏳ 로딩 중... {video['title']}")
        print(f"[VIDEO] play_video idx={self.current_index} title={video['title'][:30]}")

        self.web_widget.play(video["video_id"])
        self.update_playlist()

    def on_playback_error(self, code):
        # YouTube IFrame API 오류 코드
        errors = {
            "2": "잘못된 video ID",
            "5": "HTML5 플레이어 오류",
            "100": "영상을 찾을 수 없음 (삭제되었거나 비공개)",
            "101": "영상 소유자가 임베드를 허용하지 않음",
            "150": "영상 소유자가 임베드를 허용하지 않음",
        }
        msg = errors.get(code, f"재생 오류 (코드: {code})")
        print(f"재생 오류: {msg}")
        self.current_title.setText(f"⚠️ {msg}")

    # ── 재생 모드 ───────────────────────────────────────────────

    def toggle_loop_mode(self):
        if self.loop_btn.isChecked():
            self.shuffle_btn.setChecked(False)
            self.repeat_btn.setChecked(False)
            self.shuffle_mode = False
            self.repeat_mode = False
            self.loop_mode = True
        else:
            self.loop_mode = False

    def toggle_shuffle_mode(self):
        if self.shuffle_btn.isChecked():
            self.loop_btn.setChecked(False)
            self.repeat_btn.setChecked(False)
            self.loop_mode = False
            self.repeat_mode = False
            self.shuffle_mode = True
        else:
            self.shuffle_mode = False

    def toggle_repeat_mode(self):
        if self.repeat_btn.isChecked():
            self.loop_btn.setChecked(False)
            self.shuffle_btn.setChecked(False)
            self.loop_mode = False
            self.shuffle_mode = False
            self.repeat_mode = True
        else:
            self.repeat_mode = False

    def on_video_ended(self):
        now = QDateTime.currentMSecsSinceEpoch()
        if hasattr(self, '_last_ended_ms') and now - self._last_ended_ms < 3000:
            print(f"[ENDED] 중복 호출 무시 (idx={self.current_index})")
            return
        self._last_ended_ms = now

        print(f"[ENDED] on_video_ended 호출 — current_index={self.current_index}")

        if not self.autoplay_checkbox.isChecked() or not self.favorites:
            return

        if self.repeat_mode:
            QTimer.singleShot(500, self.play_video)
            return

        if self.shuffle_mode:
            import random
            available = [i for i in range(len(self.favorites)) if i != self.current_index]
            if available:
                next_index = random.choice(available)
                QTimer.singleShot(500, lambda: self.play_video_at_index(next_index))
            else:
                QTimer.singleShot(500, self.play_video)
            return

        next_index = self.current_index + 1
        if next_index < len(self.favorites):
            QTimer.singleShot(500, self.play_next)
        else:
            print("[LOOP] 마지막 영상 종료 → 처음으로 돌아가 재생")
            QTimer.singleShot(500, lambda: self.play_video_at_index(0))

    def play_next(self):
        if self.favorites:
            next_index = self.current_index + 1
            print(f"[NEXT] play_next: {self.current_index} → {next_index}")
            if next_index < len(self.favorites):
                self.current_index = next_index
                self.play_video()

    def play_video_at_index(self, index):
        if 0 <= index < len(self.favorites):
            self.current_index = index
            self.play_video()

    # ── 데이터 저장/로드 ────────────────────────────────────────

    def load_favorites(self):
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, "r", encoding="utf-8") as f:
                    self.favorites = json.load(f)
                    print(f"데이터 로드 성공: {len(self.favorites)}개 영상")
                    self.update_playlist()
            except Exception as e:
                print(f"데이터 로드 실패: {e}")
                self.favorites = []

    def save_favorites(self):
        try:
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(self.favorites, f, ensure_ascii=False, indent=2)
            print(f"데이터 저장 완료: {len(self.favorites)}개 영상")
        except Exception as e:
            print(f"데이터 저장 실패: {e}")


def main():
    # YouTube 자동화 감지 비활성화 (navigator.webdriver=true 방지)
    sys.argv += ['--disable-blink-features=AutomationControlled']
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    player = YouTubePlayer()
    player.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
