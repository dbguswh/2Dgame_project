"""타이틀에서 펼쳐 읽는 운하 도시 복구요원 안내서."""

import pico2d

from carbine_view import draw_prop
from controls_view import fonts as control_fonts, keycap
from effects import blended, segment
from enemy_art import draw_halo
from field_guide import CHAPTERS
from inventory import ITEM_NAMES
from item_art import draw_item
from menu_ui import GOLD, MUTED, body_font
from side_room_view import room_background
from title_view import draw_city_background
from ui_text import UIFont, font_path
from window import SCREEN_HEIGHT, SCREEN_WIDTH


PAPER = (246, 236, 213)
INK = (39, 40, 33)
FOREST = (36, 67, 60)
SEPIA = (110, 77, 38)
RULE = (185, 166, 133)
BRASS = (175, 133, 74)
LEFT, RIGHT = 80, 515
PAGE_WIDTH = 365
_bold_fonts = {}


def clear_resources():
    for font in _bold_fonts.values():
        font.close()
    _bold_fonts.clear()


def bold(size):
    if size not in _bold_fonts:
        face = font_path().with_name('malgunbd.ttf')
        _bold_fonts[size] = UIFont(size, face if face.is_file() else None)
    return _bold_fonts[size]


def fill(left, bottom, right, top, color):
    pico2d.draw_rectangle(left, bottom, right, top, *color, filled=True)


def outline(left, bottom, right, top, color):
    pico2d.draw_rectangle(left, bottom, right, top, *color)


def rule(left, right, y, color=RULE):
    pico2d.draw_line(left, y, right, y, *color)


def write(font, x, y, *rows, gap=26):
    for row in rows:
        font.draw(x, y, row, INK)
        y -= gap


def page_title(x, title):
    bold(31).draw(x, 422, title, INK)
    rule(x, x + PAGE_WIDTH, 396)
    fill(x, 395, x + 37, 397, BRASS)


def note(x, bottom, top):
    fill(x, bottom, x + PAGE_WIDTH, top, (235, 223, 194))
    fill(x, bottom, x + 2, top, BRASS)


def ink_key(mark, x, y, width=36):
    fill(x, y - 12, x + width, y + 12, FOREST)
    rule(x, x + width, y - 12, BRASS)
    small, _ = control_fonts()
    small.draw(x + 8, y, mark, PAPER)


def draw_story(font):
    page_title(LEFT, '불이 꺼진 운하 도시')
    bold(20).draw(LEFT, 364, '정전과 침입자', FOREST)
    write(font, LEFT, 331, '도시의 조명망이 끊겼다.',
          '어두워진 거리에 침입자가 나타났고,',
          '주민들은 비상 조명이 남은 대피소로 피했다.')

    note(LEFT, 112, 226)
    bold(20).draw(LEFT + 15, 202, 'Warden의 임무', SEPIA)
    bold(25).draw(LEFT + 15, 166, '도시의 불을 되살려라', FOREST)
    write(font, LEFT + 15, 133, '광검과 랜턴을 들고 조명탑까지 간다.')

    page_title(RIGHT, '옛 복구팀의 흔적')
    draw_prop(RIGHT + PAGE_WIDTH/2, 271, 304, 'environments/repair_team_photo')
    write(font, RIGHT + 10, 137, '앞서 조명탑으로 향한 복구팀이 있었다.',
          '장비를 맡았던 정비공은 도시에 남았다.')


def steps(font, x, rows):
    pico2d.draw_line(x + 12, 153, x + 12, 365, *RULE)
    for index, (title, detail) in enumerate(rows):
        y = 362 - index*70
        pico2d.draw_circle(x + 12, y, 11, *FOREST, filled=True)
        body_font().draw(x + 7, y, str(index + 1), PAPER)
        bold(20).draw(x + 37, y, title, FOREST)
        write(font, x + 37, y - 27, detail)


def draw_mission(font):
    page_title(LEFT, '도시 복구 경로')
    steps(font, LEFT, (
        ('운하 주택가', '퓨즈를 설치해 다리를 펼친다.'),
        ('운하 병원', '두 부품으로 비상 전원을 켠다.'),
        ('중앙 변전소', '차단기를 작동해 조명탑 전력을 잇는다.'),
        ('중앙 조명탑', '그림자 핵을 봉쇄해 도시를 밝힌다.'),
    ))
    page_title(RIGHT, '첫 임무 · 주택가')
    steps(font, RIGHT, (
        ('표식 적 처치', '오른쪽 골목을 돌파한다.'),
        ('제어함 확인', '발판을 올라 중앙 제어함을 찾는다.'),
        ('퓨즈 확보', '옥상을 지나 동쪽 보관실로 간다.'),
        ('다리 개방', '제어함에 퓨즈를 설치하고 다리를 건넌다.'),
    ))
    ink_key('E', RIGHT + 37, 96, 25)
    body_font().draw(RIGHT + 74, 96, '퓨즈 설치 · 출구 조작', SEPIA)


def draw_combat(font):
    page_title(LEFT, '움직임과 광검')
    controls = (
        ('←  →', '좌우 이동'),
        ('Shift', '누른 채 이동하면 달리기'),
        ('Space', '점프'),
        ('W / ↑W', '연격·공중 베기 / 올려 베기'),
        ('S', '적을 지나쳐 베고 복귀'),
        ('D', '길게 눌렀다 떼는 강공격'),
        ('E / Esc', '상호작용 / 일시정지'),
    )
    for index, (mark, label) in enumerate(controls):
        y = 365 - index*39
        ink_key(mark, LEFT, y, 80)
        write(font, LEFT + 97, y, label)
        if index < len(controls) - 1:
            rule(LEFT + 97, LEFT + PAGE_WIDTH, y - 19)

    page_title(RIGHT, '빛으로 전투하기')
    for y, mark, action, cost, detail in (
        (362, 'Q', '섬광', '20', '가까운 적의 공격을 끊는다.'),
        (285, 'R', '투광기', '50', '주변을 밝혀 적을 밀어낸다.'),
    ):
        ink_key(mark, RIGHT, y)
        bold(20).draw(RIGHT + 48, y, action, FOREST)
        body_font().draw(RIGHT + 243, y, '배터리 ' + cost, SEPIA)
        write(font, RIGHT + 48, y - 28, detail)

    note(RIGHT, 93, 218)
    bold(20).draw(RIGHT + 14, 194, '전력을 복구하면 출현이 멈춘다', FOREST)
    write(font, RIGHT + 14, 165, '어둠이 남으면 처치한 적도 다시 나타난다.',
          '시작할 때 체력 3칸 · 배터리 100',
          '체력이 바닥나면 안전 지점으로 복귀', gap=25)


def draw_equipment(font):
    page_title(LEFT, '보급품과 조작')
    details = ('체력 1칸 회복', '잠시 무기 피해 증가',
               '폭발로 적 공격 끊기', '한동안 공격 1회 방어')
    for slot, (name, detail) in enumerate(zip(ITEM_NAMES, details)):
        y = 367 - slot*58
        ink_key(str(slot + 1), LEFT, y - 6, 28)
        draw_item(slot, LEFT + 57, y - 6, 36)
        bold(20).draw(LEFT + 86, y, name, FOREST)
        write(font, LEFT + 86, y - 25, detail)
    rule(LEFT, LEFT + PAGE_WIDTH, 147)
    body_font().draw(LEFT, 127, '1~4 선택 · F 사용', SEPIA)
    body_font().draw(LEFT, 102, '광탄은 F 유지 → 방향키 조준 → 놓기', INK)

    page_title(RIGHT, '출발 전 장비 점검')
    bold(20).draw(RIGHT, 367, '보급함', FOREST)
    write(font, RIGHT, 337, 'E로 열기 · 잠금 조건은 가까이서 확인')
    bold(20).draw(RIGHT, 285, '관리소', FOREST)
    write(font, RIGHT, 254, '전력 조각으로 장비 강화',
          '처치로 얻은 돈으로 보급품 구매', gap=25)
    rule(RIGHT, RIGHT + PAGE_WIDTH, 207)
    bold(20).draw(RIGHT, 183, '첫 관리소에서 광륜 획득', FOREST)
    draw_halo(RIGHT + 322, 157, size=50)
    ink_key('A', RIGHT, 146, 31)
    write(font, RIGHT + 44, 146, '무기 전환')
    ink_key('W', RIGHT, 109, 31)
    body_font().draw(RIGHT + 44, 109, '유지 → 방향키 조준 → 놓아 투척', INK)


def draw_discovery(font):
    sites = (
        ('workshop', '숨겨진 정비실', '운하 주택가 · 선택 탐험',
         '아래 골목의 따뜻한 작업등을 살펴봐라.',
         '옛 복구팀의 사진과 장비가 남아 있다.'),
        ('control', '오래된 제어실', '운하 병원 · 선택 탐험',
         '병원에는 옛 복구팀의 기록이 남아 있다.',
         '조명탑 방호 회로의 단서를 찾아봐라.'),
    )
    for x, (kind, title, location, clue, detail) in zip((LEFT, RIGHT), sites):
        page_title(x, title)
        art = room_background(kind)
        width = 351
        height = width*art.h/art.w
        center = x + PAGE_WIDTH/2
        bottom = 181
        outline(center-width/2-3, bottom-3, center+width/2+3, bottom+height+3, BRASS)
        art.draw(center, bottom + height/2, width, height)
        bold(20).draw(x + 4, 152, location, FOREST)
        write(font, x + 4, 122, clue, detail, gap=25)


PAGES = (draw_story, draw_mission, draw_combat, draw_equipment, draw_discovery)


def draw_open_book():
    # 겹친 종이 단면과 가죽 표지 안쪽의 황동 모서리.
    with blended():
        pico2d.draw_rectangle(23, 53, 937, 477, 4, 9, 12, a=168, filled=True)
    fill(32, 59, 928, 480, (31, 48, 41))
    outline(32, 59, 928, 480, (112, 89, 57))
    outline(40, 66, 920, 473, (78, 90, 70))
    for x in (33, 912):
        for y in (60, 464):
            fill(x, y, x + 15, y + 15, (133, 99, 59))
            outline(x, y, x + 15, y + 15, BRASS)
            pico2d.draw_circle(x + 7, y + 7, 2, 231, 198, 132, filled=True)
    for left, right in ((49, 474), (486, 911)):
        fill(left + 2, 68, right - 2, 471, (162, 138, 102))
        for y in (70, 73, 76):
            rule(left + 4, right - 4, y, (210, 182, 138))
        fill(left, 78, right, 469, PAPER)
        outline(left, 78, right, 469, RULE)
        rule(left + 7, right - 7, 462, (224, 206, 166))
    for offset in range(17):
        shade = 207 + 2*offset
        color = (shade, shade-13, shade-35)
        pico2d.draw_line(473-offset, 79, 473-offset, 468, *color)
        pico2d.draw_line(487+offset, 79, 487+offset, 468, *color)
    for y in (117, 270, 420):
        segment((470, y), (490, y), (117, 85, 51), 5)
        rule(470, 490, y + 2, (222, 186, 125))


def draw_field_guide(index, font, heading):
    draw_city_background(SCREEN_WIDTH, SCREEN_HEIGHT)
    with blended():
        pico2d.draw_rectangle(0, 0, SCREEN_WIDTH - 1, SCREEN_HEIGHT - 1,
                              8, 15, 22, a=201, filled=True)
    heading.draw(49, 511, '복구요원 안내서', GOLD)
    font.draw(295, 510, CHAPTERS[index], MUTED)
    font.draw(854, 510, f'{index+1} / {len(CHAPTERS)}', GOLD)
    draw_open_book()
    PAGES[index](font)

    last = index == len(CHAPTERS) - 1
    small, keys = control_fonts()
    keycap('←  →', '책장 넘기기', 49, 31, small, keys, width=62)
    keycap('ENTER', '바로 출발', 282, 31, small, keys, width=69)
    keycap('ESC', '타이틀', 506, 31, small, keys, width=56)
    fill(749, 15, 911, 47, (135, 98, 54) if last else (49, 44, 35))
    outline(749, 15, 911, 47, BRASS)
    keycap('E', '주택가 이동' if last else '다음 장', 759, 31, small, keys, width=25)
