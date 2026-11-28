"""타이틀에서 여는 Blackout의 임무·장비 브리핑."""

from pathlib import Path

import pico2d

from carbine_view import draw_prop
from controls_view import fonts as control_fonts, keycap
from effects import blended, glow
from enemy_art import draw_halo
from field_guide import CHAPTERS
from inventory import ITEM_NAMES
from item_art import draw_item
from menu_ui import GOLD, MUTED, TEXT, body_font
from power_objectives import draw_fuse_art
from side_room_view import room_background
from stage_preview import draw_preview
from title_view import draw_city_background, draw_warden
from ui_text import UIFont, font_path
from window import SCREEN_HEIGHT, SCREEN_WIDTH


EDGE = (68, 91, 104)
CARD = (16, 28, 39)
INNER = (22, 40, 50)
TEAL = (146, 222, 205)
DARK = (10, 19, 27)
DULL_GOLD = (157, 121, 67)
ROOT = Path(__file__).resolve().parent / 'assets/images/environments'
_images = {}
_display_font = None


def clear_resources():
    global _display_font
    _images.clear()
    if _display_font is not None:
        _display_font.close()
        _display_font = None


def display_font():
    global _display_font
    if _display_font is None:
        bold = font_path().with_name('malgunbd.ttf')
        _display_font = UIFont(38, bold if bold.is_file() else None)
    return _display_font


def fill(left, bottom, right, top, color):
    pico2d.draw_rectangle(left,bottom,right,top,*color,filled=True)


def stroke(left, bottom, right, top, color):
    pico2d.draw_rectangle(left,bottom,right,top,*color)


def rule(left, right, y, color=EDGE):
    pico2d.draw_line(left,y,right,y,*color)


def panel(left, bottom, right, top, accent=EDGE):
    fill(left,bottom,right,top,CARD)
    stroke(left,bottom,right,top,accent)


def key(mark, x, y, width=40, active=False):
    _, keys = control_fonts()
    fill(x,y-12,x+width,y+12,(87,67,38) if active else (28,46,58))
    stroke(x,y-12,x+width,y+12,DULL_GOLD if active else EDGE)
    keys.draw(x+max(6,(width-7*len(mark))/2),y,mark,GOLD if active else TEXT)


def image(name):
    if name not in _images:
        _images[name] = pico2d.load_image(str(ROOT/(name+'.png')))
    return _images[name]


def picture(asset,left,bottom,width,height):
    crop_w = min(asset.w, round(asset.h*width/height))
    crop_h = min(asset.h, round(asset.w*height/width))
    asset.clip_draw((asset.w-crop_w)//2,(asset.h-crop_h)//2,crop_w,crop_h,
                    left+width/2,bottom+height/2,width,height)


def draw_story(font, heading):
    panel(40,220,920,440,DULL_GOLD)
    with blended((41,221,919,439)):
        draw_city_background(SCREEN_WIDTH,SCREEN_HEIGHT)
        pico2d.draw_rectangle(41,221,919,439,8,15,24,a=65,filled=True)
        for x in range(41,660,24):
            shade = round(226 * (1-(x-41)/660))
            pico2d.draw_rectangle(x,221,x+24,439,8,15,24,a=shade,filled=True)
        glow(798,262,105,(239,169,74),alpha=72,squash=.23)
    draw_warden(795,237,184)
    font.draw(66,406,'BLACKOUT',GOLD)
    display_font().draw(64,357,'운하 도시가 꺼졌다',TEXT)
    heading.draw(66,303,'전력을 잇고 도시를 다시 밝혀라',GOLD)
    font.draw(66,252,'복구요원  Warden',MUTED)

    for x in (40,338,636):
        panel(x,88,x+284,200)
    font.draw(58,173,'정전',TEAL)
    font.draw(58,140,'어둠 속에 침입자가 나타났다.',TEXT)
    font.draw(58,114,'주민들은 대피소로 피했다.',MUTED)
    draw_prop(387,140,67,'environments/repair_team_photo')
    font.draw(432,173,'옛 복구팀',TEAL)
    small,_ = control_fonts()
    small.draw(432,140,'먼저 조명탑으로 향한 팀.',TEXT)
    small.draw(432,115,'정비공이 도시에 남았다.',MUTED)
    draw_fuse_art(680,142,42)
    font.draw(716,173,'첫 임무',GOLD)
    font.draw(716,140,'주택가 퓨즈를 찾아',TEXT)
    font.draw(716,114,'멈춘 다리를 펼쳐라.',TEXT)


def draw_mission(font, heading):
    caption = body_font()
    regions = (
        ('운하 주택가','퓨즈를 설치해 다리 개방'),
        ('운하 병원','부품 2개로 비상 전원 복구'),
        ('중앙 변전소','차단기로 조명탑 전력 연결'),
        ('중앙 조명탑','그림자 핵 봉쇄'),
    )
    for index, (name, objective) in enumerate(regions):
        x = 40+index*222
        panel(x,296,x+214,440,DULL_GOLD if index==0 else EDGE)
        if index in (1,2):
            stage = 'hospital' if index==1 else 'substation'
            draw_preview(stage,x+1,352,212,87)
        else:
            name_key = 'residential_facades' if index==0 else 'illumination_tower'
            picture(image(name_key),x+1,352,212,87)
        fill(x+9,411,x+35,432,DARK)
        caption.draw(x+16,422,f'{index+1}',GOLD)
        font.draw(x+13,332,name,TEXT)
        caption.draw(x+13,309,objective,MUTED)

    heading.draw(40,257,'첫 임무 · 주택가',GOLD)
    key('E',666,254,31)
    caption.draw(708,254,'퓨즈 설치 · 출구 이용',TEXT)
    actions = (
        ('표식 적 처치','오른쪽 골목을 통과'),
        ('제어함 확인','발판을 올라 중앙으로'),
        ('퓨즈 회수','동쪽 보관실로 이동'),
        ('다리 복구','제어함에 설치하고 출구로'),
    )
    for index,(name,detail) in enumerate(actions):
        x=40+index*222
        panel(x,92,x+214,216)
        fill(x+14,175,x+40,199,INNER)
        caption.draw(x+23,187,f'{index+1}',TEAL)
        if index<len(actions)-1:
            caption.draw(x+186,187,'→',TEAL)
        font.draw(x+15,146,name,TEXT)
        caption.draw(x+15,116,detail,MUTED)


def draw_combat(font, heading):
    caption = body_font()
    panel(40,85,482,440)
    panel(495,85,920,440)
    heading.draw(58,417,'움직임과 광검',GOLD)
    for x,y,mark,width,label in (
        (58,374,'←  →',61,'이동'), (282,374,'SHIFT',59,'달리기'),
        (58,334,'SPACE',61,'점프'), (282,334,'E',59,'상호작용'),
    ):
        key(mark,x,y,width)
        font.draw(x+width+12,y,label,TEXT)

    rule(58,465,301)
    for i,(mark,label,detail) in enumerate((
        ('W','광검 연격','공중에서도 사용'),
        ('↑ + W','올려 베기','위쪽 적을 공격'),
        ('S','왕복 베기','적을 지나쳐 복귀'),
        ('D','충전 강공격','길게 눌렀다 떼기'),
    )):
        y=276-i*40
        key(mark,58,y,61)
        font.draw(132,y,label,TEXT)
        caption.draw(274,y,detail,MUTED)
    key('ESC',58,110,61)
    caption.draw(132,110,'일시정지',MUTED)

    heading.draw(514,417,'빛 장비',TEAL)
    for y,mark,action,cost,description in (
        (348,'Q','섬광','20','가까운 적의 공격을 끊는다'),
        (253,'R','투광기','50','빛을 설치해 적을 밀어낸다'),
    ):
        fill(514,y-38,901,y+38,INNER)
        key(mark,528,y+13,32,True)
        font.draw(571,y+13,action,TEXT)
        caption.draw(796,y+13,'배터리 '+cost,GOLD)
        font.draw(530,y-17,description,MUTED)
    caption.draw(516,184,'어둠이 남으면 적이 다시 나타난다.',MUTED)
    caption.draw(516,158,'전력을 복구하면 출현이 멈춘다.',TEAL)
    rule(514,901,137)
    caption.draw(516,117,'체력 3칸 · 배터리 100으로 출발',TEXT)
    caption.draw(516,99,'체력 소진 시 안전 지점으로 복귀',MUTED)


def draw_equipment(font, heading):
    caption = body_font()
    effects=(
        '체력 1칸 회복',
        '잠시 무기 피해 증가',
        '폭발로 적 공격 끊기',
        '한동안 공격 1회 방어',
    )
    for slot,(name,effect) in enumerate(zip(ITEM_NAMES,effects)):
        x=40+slot*222
        panel(x,251,x+214,440)
        key(str(slot+1),x+13,413,31,True)
        with blended():glow(x+108,375,59,TEAL,alpha=47,squash=.66)
        draw_item(slot,x+108,375,64)
        font.draw(x+16,306,name,TEXT)
        caption.draw(x+16,274,effect,MUTED)

    panel(40,85,477,232)
    panel(489,85,920,232)
    heading.draw(57,209,'아이템 사용',GOLD)
    key('1~4',57,173,43)
    font.draw(111,173,'선택',TEXT)
    key('F',217,173,31)
    font.draw(259,173,'사용',TEXT)
    caption.draw(57,133,'광탄은 F 유지 → 방향키 조준 → 놓기',TEAL)
    caption.draw(57,106,'E로 보급함 열기 · 가까이서 잠금 조건 확인',MUTED)

    heading.draw(506,209,'관리소',TEAL)
    caption.draw(506,177,'전력 조각으로 장비 강화 · 처치 보상금으로 보급',TEXT)
    draw_halo(866,140,size=42)
    font.draw(506,145,'첫 관리소에서 광륜 획득',GOLD)
    caption.draw(506,107,'A 무기 전환 · W 유지 → 방향키 조준 → 놓기',MUTED)


def draw_discovery(font, heading):
    caption = body_font()
    sites = (
        ('workshop','운하 주택가','숨겨진 정비실','낡은 작업등 아래 철문을 살펴봐.','옛 복구팀의 사진과 장비가 남아 있다.'),
        ('control','운하 병원','오래된 제어실','병원에 남은 옛 기록을 찾아봐.','조명탑 방호 회로의 단서가 있다.'),
    )
    for i,(kind,region,title,clue,reward) in enumerate(sites):
        x=40+i*447
        panel(x,183,x+433,440)
        picture(room_background(kind),x+1,270,431,169)
        fill(x+12,400,x+124,426,DARK)
        caption.draw(x+20,413,region,GOLD)
        heading.draw(x+17,244,title,TEXT)
        caption.draw(x+17,217,clue,MUTED)
        caption.draw(x+17,195,reward,TEAL)

    panel(40,86,920,157,DULL_GOLD)
    fill(41,87,45,156,GOLD)
    heading.draw(58,128,'첫 임무 · 오른쪽 골목으로',GOLD)
    font.draw(58,101,'화면 위에 현재 목표가 표시돼.',TEXT)
    caption.draw(703,116,'두 장소는 선택 탐험',MUTED)


PAGE_DRAWERS = (draw_story,draw_mission,draw_combat,draw_equipment,draw_discovery)


def draw_field_guide(index, font, heading):
    draw_city_background(SCREEN_WIDTH,SCREEN_HEIGHT)
    with blended():
        pico2d.draw_rectangle(0,0,SCREEN_WIDTH-1,SCREEN_HEIGHT-1,
                              6,14,22,a=225,filled=True)
    small,keys = control_fonts()
    font.draw(40,517,'복구요원 안내서',GOLD)
    small.draw(875,516,f'{index+1} / {len(CHAPTERS)}',TEXT)
    for chapter,name in enumerate(CHAPTERS):
        x=40+chapter*178
        current=chapter==index
        fill(x,453,x+168,489,(52,46,35) if current else CARD)
        stroke(x,453,x+168,489,DULL_GOLD if current else EDGE)
        if current:fill(x+1,486,x+167,489,GOLD)
        small.draw(x+14,469,name,GOLD if current else MUTED)
    PAGE_DRAWERS[index](font,heading)

    rule(40,920,66)
    keycap('←  →','장 이동',40,32,small,keys,width=58)
    keycap('ENTER','바로 출발',248,32,small,keys,width=66)
    keycap('ESC','타이틀',465,32,small,keys,width=52)
    last=index==len(CHAPTERS)-1
    fill(735,13,920,52,(135,99,52) if last else (49,45,37))
    stroke(735,13,920,52,GOLD)
    key('E',746,32,30,True)
    font.draw(788,32,'주택가 이동' if last else '다음 장',TEXT)
