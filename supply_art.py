"""금속 보급 상자의 닫힘·중간·열림 스프라이트. 지급 판정과 독립적이다."""

import json
from pathlib import Path

import pico2d
from controls_view import fonts, keycap
from inventory import ITEM_NAMES
from item_art import draw_item


ROOT = Path(__file__).resolve().parent / 'assets/images/items'
_image = None
_data = None
LOCKED = (237, 190, 109)
READY = (140, 220, 193)


def clear_resources():
    global _image, _data
    _image = _data = None


def draw_supply_case(x, feet_y, progress):
    global _image, _data
    if _image is None:
        _data = json.loads((ROOT/'supply_case.json').read_text(encoding='utf-8'))
        _image = pico2d.load_image(str(ROOT/_data['image']))
    frame = _data['frames'][min(2, int(max(0, progress)*3))]
    left,top,right,bottom = frame['bounds']
    feet_x,feet_top = frame['feet']
    width,height = right-left,bottom-top
    scale = 58/_data['reference_width']
    _image.clip_draw(left,_data['source_size'][1]-bottom,width,height,
                     x+(left+width/2-feet_x)*scale,feet_y+(feet_top-top-height/2)*scale,
                     width*scale,height*scale)


def draw_latch(x, y, locked):
    """열린 고리와 닫힌 고리의 실루엣도 색과 함께 구분한다."""
    color = LOCKED if locked else READY
    left, right = (x-3, x+3) if locked else (x, x+6)
    pico2d.draw_line(left,y+3,left,y+6,*color)
    pico2d.draw_line(left,y+6,right,y+6,*color)
    pico2d.draw_line(right,y+6,right,y+(2 if locked else 4),*color)
    pico2d.draw_rectangle(x-5,y-5,x+5,y+2,*color,filled=True)
    pico2d.draw_line(x,y-3,x,y-1,33,46,48)


def draw_supply_markers(stage, player, camera_x, width):
    for box in stage.supply_boxes:
        x = box.x - camera_x
        if (box.opened or not 18 < x < width-18 or abs(box.x-player.x)>176
                or abs(box.feet_y-player.feet_y)>40):
            continue
        y = box.feet_y + 43
        locked = bool(stage.supply_lock_reason(box))
        pico2d.draw_rectangle(x-10,y-11,x+10,y+11,18,30,34,filled=True)
        pico2d.draw_rectangle(x-10,y-11,x+10,y+11,99,109,99)
        draw_latch(x,y,locked)


def draw_supply_prompt(box, reason, camera_x, width):
    panel_width = 232
    box_x = box.x - camera_x
    x = box_x - panel_width/2
    y = box.feet_y + 126
    if y > 398:
        # 높은 발판에서는 머리와 상단 HUD를 피해 상자 옆에 배치한다.
        x = box_x - panel_width - 53 if box_x >= width/2 else box_x + 53
        y = min(398, box.feet_y + 76)
    x = max(12, min(x, width - panel_width - 12))
    half = 24 if reason else 16
    color = LOCKED if reason else READY
    pico2d.draw_rectangle(x,y-half,x+panel_width,y+half,14,27,34,filled=True)
    pico2d.draw_rectangle(x,y-half,x+panel_width,y+half,83,109,109)
    pico2d.draw_line(x,y-half,x,y+half,*color)
    small, keys = fonts()
    name = f'{ITEM_NAMES[box.item]} 보급함'
    if reason:
        draw_latch(x+17,y+11,locked=True)
        small.draw(x+32,y+11,f'{name} · 잠김',(233,233,213))
        small.draw(x+32,y-10,reason,color)
    else:
        draw_item(box.item,x+18,y,24)
        small.draw(x+36,y,name,(233,233,213))
        keycap('E','열기',x+166,y,small,keys,width=22)
