"""
py2app을 사용한 macOS 앱 생성 스크립트
"""
from setuptools import setup

APP = ['youtube_final.py']
DATA_FILES = [
    ('', ['youtube_favorites.json'])
]
OPTIONS = {
    'argv_emulation': True,
    'packages': ['PyQt5'],
    'includes': [
        'PyQt5.QtCore',
        'PyQt5.QtWidgets', 
        'PyQt5.QtWebEngineWidgets',
        'PyQt5.QtWebChannel',
        'PyQt5.QtGui'
    ],
    'excludes': ['tkinter'],
    'plist': {
        'CFBundleName': 'YouTube Player',
        'CFBundleDisplayName': 'YouTube Player',
        'CFBundleIdentifier': 'com.youtube.player',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'NSHighResolutionCapable': True,
    }
}

setup(
    app=APP,
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
    name='YouTube Player',
    version='1.0.0',
    description='YouTube 내장 플레이어',
    author='YouTube Player Team'
)