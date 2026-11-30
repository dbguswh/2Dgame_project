"""수호자가 휘청이고 주저앉는 동안 핵실을 클로즈업한다."""

from math import ceil, cos, pi, sin

import pico2d
from pico2d import pico2d as canvas
import sdl2

from effects import blended, glow, polygon, segment
from enemy_art import draw_enemy
from guardian_finish import BREAK_AT, KNEEL_AT, ease
from ui_text import UIFont
from window import SCREEN_HEIGHT, SCREEN_WIDTH, clear_frame


_scene_texture = None
_renderer = None
_scene_scale = 0


def clear_resources():
    global _scene_texture, _renderer, _scene_scale
    if _scene_texture is not None and _renderer is canvas.renderer:
        sdl2.SDL_DestroyTexture(_scene_texture)
    _scene_texture = _renderer = None
    _scene_scale = 0


def scene_texture(scale):
    global _scene_texture, _renderer, _scene_scale
    if _renderer is not canvas.renderer or _scene_scale!=scale:
        clear_resources()
        _scene_texture = sdl2.SDL_CreateTexture(canvas.renderer, sdl2.SDL_PIXELFORMAT_RGBA32,
                                               sdl2.SDL_TEXTUREACCESS_TARGET, SCREEN_WIDTH*scale, SCREEN_HEIGHT*scale)
        _renderer = canvas.renderer
        _scene_scale = scale
    return _scene_texture


def draw_fall(finish, camera_x, stage_width):
    boss, t = finish.guardian, finish.elapsed
    sway = ease(.10,.51,t)
    settle = ease(.51,KNEEL_AT,t)
    dissolve = ease(BREAK_AT,1.78,t)
    frame = 4 if t<.51 else 2 if t<KNEEL_AT else 5
    recoil = finish.impact.direction*(21*sway+5*settle)
    recoil = max(20-boss.x,min(stage_width-24-boss.x,recoil))
    angle = finish.impact.direction*(-.18*sway+.30*settle)*(1-.80*ease(KNEEL_AT,1.14,t))
    draw_enemy(boss,'core_guardian',frame,camera_x,rotation=angle,recoil=recoil,
               opacity=1-dissolve,feet_pivot=True)
    return boss.x-camera_x+recoil


def draw_fall_effects(finish, x, camera_x):
    boss, t = finish.guardian, finish.elapsed
    y = boss.feet_y
    finish.impact.draw(camera_x)
    with blended():
        flash=1-ease(0,.22,t)
        if flash>0:
            hit=finish.impact
            hx=hit.x-camera_x
            glow(hx,hit.y,51,(255,221,156),alpha=168*flash)
            for i in range(8):
                a=i*pi/4
                radius=8+(1-flash)*37
                pico2d.draw_line(hx+cos(a)*radius,hit.y+sin(a)*radius,
                                 hx+cos(a)*(radius+11),hit.y+sin(a)*(radius+11),
                                 255,246,218,a=int(243*flash))
        ground = (t-KNEEL_AT)/.36
        if 0<=ground<1:
            glow(x,y+4,38+ground*76,(213,174,228),alpha=143*(1-ground),squash=.23)
            for i in range(12):
                side = -1 if i%2 else 1
                px = x+side*(10+ground*(38+i*4))
                py = y+7+sin(pi*ground)*(9+i%4*6)
                polygon(((px-3,py),(px,py+4),(px+5,py-1)),(167,161,177),150*(1-ground))
        charge = ease(.88,BREAK_AT,t)*(1-ease(BREAK_AT,1.71,t))
        if charge>0:
            glow(x,y+55,24+charge*20,(190,112,235),alpha=190*charge)
            glow(x,y+55,9,(240,204,255),alpha=190*charge)
        burst = (t-BREAK_AT)/.61
        if 0<=burst<1:
            glow(x,y+60,57+burst*41,(205,116,247),alpha=185*(1-burst))
            for ring in (0,.24):
                progress=(burst-ring)/(1-ring)
                if not 0<=progress<1:continue
                radius=25+110*progress
                for i in range(24):
                    a,b=i*pi/12,(i+1)*pi/12
                    pico2d.draw_line(x+cos(a)*radius,y+9+sin(a)*radius*.15,
                                     x+cos(b)*radius,y+9+sin(b)*radius*.15,
                                     245,197,255,a=int(213*(1-progress)))
            for i in range(28):
                angle = i*2.39996
                speed = 51+i%8*12
                px = x+cos(angle)*(11+speed*burst)
                py = y+52+sin(angle)*(12+speed*burst*.73)-35*burst**2
                color = (205,116,247) if i%3 else (221,201,239)
                size = 2+i%4
                polygon(((px,py+size),(px+size+2,py),(px+1,py-size),(px-size,py-1)),color,226*(1-burst))


def draw_cinematic(game, draw_scene):
    finish = game.guardian_finish
    camera_x = finish.camera(game.stage,game.player)
    focus = finish.focus
    scale = max(1,min(3,ceil(min(UIFont.display_scale()))))
    texture = scene_texture(scale)
    if texture and sdl2.SDL_SetRenderTarget(canvas.renderer,texture)==0:
        try:
            sdl2.SDL_RenderSetScale(canvas.renderer,scale,scale)
            clear_frame()
            draw_scene(camera_x)
        finally:
            sdl2.SDL_SetRenderTarget(canvas.renderer,None)
        zoom = 1+.56*focus
        width,height = round(SCREEN_WIDTH/zoom),round(SCREEN_HEIGHT/zoom)
        guardian = finish.guardian
        # 바닥에 닿는 무릎과 마지막 타격 지점을 프레임에 남긴다.
        center_x = SCREEN_WIDTH/2+(guardian.x-camera_x-SCREEN_WIDTH/2)*focus
        center_y = SCREEN_HEIGHT/2+(SCREEN_HEIGHT-guardian.feet_y-87-SCREEN_HEIGHT/2)*focus
        impact = (finish.elapsed-KNEEL_AT)/.22
        if game.settings.screen_shake and 0<=impact<1:
            center_y += sin(impact*18)*4*(1-impact)
        left = round(max(0,min(SCREEN_WIDTH-width,center_x-width/2)))
        top = round(max(0,min(SCREEN_HEIGHT-height,center_y-height/2)))
        sdl2.SDL_RenderCopy(canvas.renderer,texture,sdl2.SDL_Rect(left*scale,top*scale,width*scale,height*scale),None)
    else:
        draw_scene(camera_x)

    bar = round(41*focus)
    if bar:
        pico2d.draw_rectangle(0,0,SCREEN_WIDTH-1,bar,7,9,16,filled=True)
        pico2d.draw_rectangle(0,SCREEN_HEIGHT-bar,SCREEN_WIDTH-1,SCREEN_HEIGHT-1,7,9,16,filled=True)
        for y in (bar,SCREEN_HEIGHT-bar):
            segment((0,y),(SCREEN_WIDTH-1,y),(32,30,43),1)
