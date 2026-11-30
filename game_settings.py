"""Per-user settings shared by the title, pause menu, HUD and audio mixer."""

from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


SETTINGS_PATH = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'Blackout' / 'settings.json'
OPTION_ROWS = (
    ('music', '배경음 음량', '구역 음악과 엔딩곡의 크기를 조절합니다.'),
    ('effects', '효과음 음량', '공격, 발소리, 환경 장치와 메뉴의 소리입니다.'),
    ('fullscreen', '전체화면', '모니터 전체에 게임 화면을 표시합니다.'),
    ('key_hints', '하단 조작 안내', '게임 화면 아래에 조작키를 표시합니다.'),
    ('direction_hint', '목표 방향 표시', '화면 안팎에서 다음 목표의 방향을 표시합니다.'),
    ('screen_shake', '화면 흔들림', '피격과 장치 충격에 따라 카메라가 흔들립니다.'),
)
VOLUME_KEYS = ('music', 'effects')


@dataclass
class GameSettings:
    music: int = 100
    effects: int = 100
    fullscreen: bool = False
    key_hints: bool = True
    direction_hint: bool = True
    screen_shake: bool = True

    @classmethod
    def load(cls, path):
        settings = cls()
        try:
            values = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return settings
        if not isinstance(values, dict):
            return settings
        for key, initial in asdict(settings).items():
            value = values.get(key)
            if type(value) is type(initial):
                setattr(settings, key, max(0, min(100, value)) if key in VOLUME_KEYS else value)
        return settings

    def save(self, path):
        temp = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as file:
                temp = Path(file.name)
                json.dump(asdict(self), file, indent=2)
            temp.replace(path)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)

    def adjusted_value(self, key, step):
        current = getattr(self, key)
        if key in VOLUME_KEYS:
            return max(0, min(100, current + 10*step))
        return not current
