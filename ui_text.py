"""화면 표시 배율에 맞춰 한글을 렌더링하고 문자열 텍스처를 재사용한다."""

from collections import OrderedDict
from ctypes import byref, c_float, c_int
import os
from pathlib import Path

import pico2d
from pico2d import pico2d as canvas
import sdl2
from sdl2 import sdlttf

from window import SCREEN_HEIGHT


def font_path():
    windows_font = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts/malgun.ttf'
    if windows_font.is_file():
        return windows_font
    return Path(pico2d.__file__).parent / 'data/ConsolaMalgun.ttf'


class UIFont:
    CACHE_LIMIT = 256

    def __init__(self, size, path=None):
        self.size = size
        self.path = Path(path) if path is not None else font_path()
        self._font = None
        self._renderer = None
        self._pixel_size = None
        self._cache = OrderedDict()

    @staticmethod
    def display_scale():
        x, y = c_float(), c_float()
        sdl2.SDL_RenderGetScale(canvas.renderer, byref(x), byref(y))
        return x.value, y.value

    def _prepare(self, scale):
        # 창 크기가 달라도 실제 글꼴 픽셀 크기가 같다면 텍스처를 재사용한다.
        size = max(1, round(self.size * scale))
        if self._font is not None and self._renderer is canvas.renderer and size == self._pixel_size:
            return
        self.close()
        self._font = sdlttf.TTF_OpenFont(str(self.path).encode('utf-8'), size)
        if not self._font:
            raise RuntimeError(f'글꼴을 열 수 없습니다: {self.path.name}')
        self._pixel_size = size
        self._renderer = canvas.renderer
        # NORMAL에서는 작은 크기의 맑은 고딕 한글(예: '맡')의 세로획이 사라진다.
        # LIGHT는 가로 방향을 픽셀 격자에 강제로 맞추지 않아 획의 형태를 보존한다.
        sdlttf.TTF_SetFontHinting(self._font, sdlttf.TTF_HINTING_LIGHT)

    def _text(self, text, color):
        key = (text, tuple(color))
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]
        surface = sdlttf.TTF_RenderUTF8_Blended(self._font, text.encode('utf-8'), sdl2.SDL_Color(*color, 255))
        if not surface:
            raise RuntimeError('문자열을 그릴 수 없습니다')
        try:
            width, height = surface.contents.w, surface.contents.h
            texture = sdl2.SDL_CreateTextureFromSurface(canvas.renderer, surface)
        finally:
            sdl2.SDL_FreeSurface(surface)
        if not texture:
            raise RuntimeError('글자 텍스처를 생성할 수 없습니다')
        sdl2.SDL_SetTextureBlendMode(texture, sdl2.SDL_BLENDMODE_BLEND)
        # 글자 자체의 안티앨리어싱은 유지하고 추가 선형 보간을 막는다.
        sdl2.SDL_SetTextureScaleMode(texture, sdl2.SDL_ScaleModeNearest)
        self._cache[key] = (texture, width, height)
        if len(self._cache) > self.CACHE_LIMIT:
            _, (old_texture, _, _) = self._cache.popitem(last=False)
            sdl2.SDL_DestroyTexture(old_texture)
        return self._cache[key]

    def measure(self, text):
        sx, sy = self.display_scale()
        self._prepare(min(sx,sy))
        width, height = c_int(), c_int()
        sdlttf.TTF_SizeUTF8(self._font,text.encode('utf-8'),byref(width),byref(height))
        return width.value/sx, height.value/sy

    def draw(self, x, y, text, color=(0, 0, 0)):
        if not text:
            return
        sx, sy = self.display_scale()
        self._prepare(min(sx,sy))
        texture, width, height = self._text(text, color)
        left = round(x * sx)
        top = round((SCREEN_HEIGHT - 1 - y) * sy - height / 2)
        rect = sdl2.SDL_Rect(left, top, width, height)
        # 앤티앨리어싱된 글꼴 픽셀을 뷰포트 안에 1:1 복사한다.
        # 배율 변경은 그리기 한 번으로 제한해 뒤의 이미지와 좌표에는 영향이 없다.
        if sx == 1.0 and sy == 1.0:
            sdl2.SDL_RenderCopy(canvas.renderer, texture, None, byref(rect))
            return
        sdl2.SDL_RenderSetScale(canvas.renderer, 1.0, 1.0)
        try:
            sdl2.SDL_RenderCopy(canvas.renderer, texture, None, byref(rect))
        finally:
            sdl2.SDL_RenderSetScale(canvas.renderer, sx, sy)

    def close(self):
        if self._renderer is canvas.renderer:
            for texture, _, _ in self._cache.values():
                sdl2.SDL_DestroyTexture(texture)
        self._cache.clear()
        if self._font:
            sdlttf.TTF_CloseFont(self._font)
        self._font = None
        self._renderer = None
        self._pixel_size = None
