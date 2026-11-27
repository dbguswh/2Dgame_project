"""병원 권취 셔터와 변전소 연결 출입문의 별도 구성요소를 실제 진행률로 그린다."""
import json
from pathlib import Path
from math import cos,sin,pi
import pico2d
from effects import blended,glow,segment

ROOT=Path(__file__).resolve().parent/'assets/images/environments'
_asset=None
AMBER=(236,190,107)
GREEN=(141,220,174)
OFF=(112,91,79)


def clear_resources():
    global _asset
    _asset=None


def sprite(name,x,bottom,width,height):
    global _asset
    if _asset is None:
        d=json.loads((ROOT/'hospital_access.json').read_text(encoding='utf8'))
        _asset=pico2d.load_image(str(ROOT/d['image'])),d['frames']
    image,frames=_asset
    image.clip_draw(*frames[name]['clip'],x,bottom+height/2,width,height)


def draw_shutter(stage,camera_x):
    door=stage.ward.gate;x=door.x-camera_x;y=door.feet_y;top=y+door.height
    # 패널이 가이드 안에서 위로 들어가고 권취함·레일은 열린 뒤에도 남는다.
    travel=door.progress*door.height
    with blended((x-24,y,x+24,top)):
        if not door.is_open:sprite('shutter_panel',x,y+travel,48,door.height)
    sprite('shutter_guides',x+5,y-4,86,door.height+25)
    color=GREEN if door.is_open else AMBER if stage.ward.activated else OFF
    pico2d.draw_line(x-12,top+4,x+12,top+4,*color)
    # 모터의 작은 회전축만 움직인다. 새 빛줄기나 화면 전체 연결선을 사용하지 않는다.
    angle=stage.ward.power_elapsed*18 if not door.is_open else 18
    if stage.ward.activated:
        mx,my=x+37,top+9
        pico2d.draw_circle(round(mx),round(my),4,133,115,76)
        for i in range(3):
            a=angle+i*pi*2/3
            segment((mx,my),(mx+cos(a)*3,my+sin(a)*3),AMBER,1)


def draw_exit(stage,camera_x):
    door=stage.doors['exit'];x=door.x-camera_x;y=door.feet_y
    if not -90<x<1050:return
    draw_passage(x, y, door.progress, 186)
    color=GREEN if door.is_open else AMBER if stage.fixture_powered else OFF
    segment((x-35,y),(x+35,y),color,3)


def draw_passage(x, y, progress, height):
    # 두 문짝은 같은 개구부 안에서 좌우로 수납된다. 내부는 플레이어 뒤에 그린다.
    scale = height / 186
    half = 33 * scale
    interior = 134 * scale
    ease = progress * progress * (3 - 2 * progress)
    left, right, bottom, top = x-half, x+half, y+2, y+2+interior
    with blended((left,bottom,right,top)):
        sprite('corridor', x, bottom, half*2, interior)
        shade = round(110 * (1 - ease))
        if shade:pico2d.draw_rectangle(left,bottom,right,top,9,18,24,a=shade,filled=True)
        if progress < 1:
            shift = half * (.5 + ease) + ease * scale
            sprite('left_leaf', x-shift, bottom, half, interior)
            sprite('right_leaf', x+shift, bottom, half, interior)
    sprite('exit_frame', x, y, 116*scale, height)


def draw_exit_labels(stage,font,camera_x,player=None):
    # 이미 바닥에 있는 표시등만 순차 점등한다. 회로 경로를 새 화살표로 그리지 않는다.
    for i,wx in enumerate((1512,1560,1608)):
        c=GREEN if stage.fixture_powered and stage.power_restore_elapsed>=i*.15 else (67,91,91)
        segment((wx-camera_x-5,98),(wx-camera_x+5,98),c,3)
    x=stage.exit_position[0]-camera_x;y=stage.exit_position[1]
    if not -100<x<1060:return
    door=stage.doors['exit'];ready=stage.fixture_powered and door.is_open
    color=GREEN if ready else AMBER if stage.fixture_powered else (164,180,179)
    # 명패를 문/보급함 위로 분리하고 출구임을 항상 같은 위치에서 보여 준다.
    with blended():
        pico2d.draw_rectangle(x-69,y+207,x+69,y+228,15,28,33,a=235,filled=True)
        pico2d.draw_line(x-69,y+207,x+69,y+207,*color,a=180)
    font.draw(x-59,y+218,'변전소 연결 통로',color)
    # 문틀의 의료 십자와 분리한 작은 상태줄.
    for dx,key in ((-24,'A'),(10,'B')):
        c=GREEN if stage.installed[key] else OFF
        font.draw(x+dx,y+193,key,c)
        pico2d.draw_circle(round(x+dx+17),round(y+193),2,*c,filled=True)
    if ready:
        # 출구의 바닥/틀 안에서만 작게 비춘다. 전투 빛·적 억제는 만들지 않는다.
        with blended():glow(x,y+35,24,GREEN,alpha=23,squash=1.4)
        near=(player is not None and player.motion.on_ground and abs(player.x-stage.exit_position[0])<=48
              and abs(player.feet_y-y)<=8)
        if near:font.draw(x-28,y+246,'E  진입',AMBER)
    elif stage.fixture_powered:font.draw(x-25,y+246,'개방 중',AMBER)
