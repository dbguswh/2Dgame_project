import ctypes
import os
import unittest
from unittest.mock import patch

import pico2d
from pico2d import pico2d as canvas
import sdl2
from sdl2 import sdlttf

from ui_text import UIFont


class UITextRenderTests(unittest.TestCase):
    def setUp(self):
        environment = patch.dict(os.environ, SDL_VIDEODRIVER='dummy', SDL_RENDER_DRIVER='software')
        environment.start()
        self.addCleanup(environment.stop)
        pico2d.open_canvas(960, 540, sync=False)
        sdl2.SDL_RenderSetLogicalSize(canvas.renderer, 960, 540)
        self.font = UIFont(18)

    def tearDown(self):
        self.font.close()
        pico2d.close_canvas()

    def render_sample(self, pos=(20,400)):
        sdl2.SDL_SetRenderDrawColor(canvas.renderer, 0, 0, 0, 255)
        sdl2.SDL_RenderClear(canvas.renderer)
        self.font.draw(*pos, '주택가 전력 복구 123', (255, 255, 255))
        width, height = ctypes.c_int(), ctypes.c_int()
        sdl2.SDL_GetRendererOutputSize(canvas.renderer, ctypes.byref(width), ctypes.byref(height))
        pixels = (ctypes.c_uint8 * (width.value * height.value * 4))()
        self.assertEqual(sdl2.SDL_RenderReadPixels(canvas.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32,
                                                 pixels, width.value * 4), 0)
        visible = [i // 4 for i in range(0, len(pixels), 4) if pixels[i] > 30]
        self.assertTrue(visible, '실제 출력 화면에 글자가 그려져야 함')
        columns = [i % width.value for i in visible]
        shades = {pixels[i] for i in range(0, len(pixels), 4) if 0 < pixels[i] < 255}
        return max(columns) - min(columns) + 1, shades

    def test_korean_glyphs_render_with_antialiased_edges_at_enlarged_size(self):
        sdl2.SDL_SetWindowSize(canvas.window, 1440, 810)
        _, shades = self.render_sample()
        for character in '주택가전력복구':
            self.assertNotEqual(sdlttf.TTF_GlyphIsProvided(self.font._font, ord(character)), 0)
        self.assertGreater(len(shades), 8)

    def test_resize_with_letterboxing_preserves_logical_text_width(self):
        native_width, _ = self.render_sample()
        sdl2.SDL_SetWindowSize(canvas.window, 1440, 900)
        enlarged_width, _ = self.render_sample()
        self.assertAlmostEqual(enlarged_width / 1.5, native_width, delta=6)

    def test_malgun_dialogue_keeps_the_vertical_stroke_in_mat(self):
        if self.font.path.name.lower() != 'malgun.ttf':
            self.skipTest('맑은 고딕의 26px 힌팅 증상 재현')
        sdl2.SDL_SetWindowSize(canvas.window,1388,800)
        self.font.draw(72,247,'나는 마지막 복구팀에서 장비를 맡았네.')
        surface=sdlttf.TTF_RenderUTF8_Blended(self.font._font,'맡'.encode(),sdl2.SDL_Color(255,255,255,255))
        rgba=sdl2.SDL_ConvertSurfaceFormat(surface,sdl2.SDL_PIXELFORMAT_RGBA32,0)
        try:
            glyph=rgba.contents
            raw=ctypes.string_at(glyph.pixels,glyph.pitch*glyph.h)
            ink={(x,y) for y in range(glyph.h) for x in range(glyph.w) if raw[y*glyph.pitch+x*4+3]>=80}
            left=min(x for x,_ in ink);right=max(x for x,_ in ink)
            top=min(y for _,y in ink);bottom=max(y for _,y in ink)
            # 위쪽 오른편에 'ㅏ'의 세로획이 있어야 한다. 기본 힌팅에서는 가로획만 남았다.
            upper_end=top+round((bottom-top)*.55)
            stroke=max(sum((x,y) in ink for y in range(top,upper_end))
                       for x in range(left+round((right-left)*.65),right+1))
            self.assertGreaterEqual(stroke,8)
        finally:
            sdl2.SDL_FreeSurface(rgba);sdl2.SDL_FreeSurface(surface)

    def test_fractional_window_sizes_preserve_native_glyph_pixels(self):
        text='주택가 전력 복구 123'
        pos=(212.37,89.25)
        for width,height in ((1280,720),(1388,800),(747,421)):
            with self.subTest(size=(width,height)):
                sdl2.SDL_SetWindowSize(canvas.window,width,height)
                scale_before=self.font.display_scale()
                self.render_sample(pos)
                self.assertEqual(self.font.display_scale(),scale_before)
                surface=sdlttf.TTF_RenderUTF8_Blended(self.font._font,text.encode(),sdl2.SDL_Color(255,255,255,255))
                rgba=sdl2.SDL_ConvertSurfaceFormat(surface,sdl2.SDL_PIXELFORMAT_RGBA32,0)
                try:
                    src=rgba.contents
                    raw=ctypes.string_at(src.pixels,src.pitch*src.h)
                    sx,sy=scale_before
                    origin=sdl2.SDL_Rect()
                    sdl2.SDL_RenderSetScale(canvas.renderer,1,1)
                    sdl2.SDL_RenderGetViewport(canvas.renderer,ctypes.byref(origin))
                    sdl2.SDL_RenderSetScale(canvas.renderer,sx,sy)
                    left=origin.x+round(pos[0]*sx)
                    top=origin.y+round((539-pos[1])*sy-src.h/2)
                    rect=sdl2.SDL_Rect(left,top,src.w,src.h)
                    pixels=(ctypes.c_uint8*(src.w*src.h*4))()
                    self.assertEqual(sdl2.SDL_RenderReadPixels(canvas.renderer,ctypes.byref(rect),sdl2.SDL_PIXELFORMAT_RGBA32,pixels,src.w*4),0)
                    difference=max(abs(raw[y*src.pitch+x*4+3]-pixels[(y*src.w+x)*4])
                                   for y in range(src.h) for x in range(src.w))
                    self.assertLessEqual(difference,2,msg='모든 글꼴 픽셀이 실제 출력과 맞아야 함')
                finally:
                    sdl2.SDL_FreeSurface(rgba);sdl2.SDL_FreeSurface(surface)


if __name__ == '__main__':
    unittest.main()
