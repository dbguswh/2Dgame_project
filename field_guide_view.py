"""타이틀에서 읽는 운하 도시 복구요원 안내서."""

import pico2d

from carbine_view import draw_prop
from controls_view import fonts as control_fonts, keycap
from effects import blended
from field_guide import CHAPTERS
from item_art import draw_item
from menu_ui import GOLD, MUTED, body_font
from side_room_view import room_background
from title_view import draw_city_background
from window import SCREEN_HEIGHT, SCREEN_WIDTH


PAPER = (246, 236, 212)
INK = (32, 37, 35)
TEAL = (33, 75, 75)
RULE = (178, 163, 131)
BRASS = (188, 148, 88)
LEFT, RIGHT = 76, 513
COLUMN_WIDTH = 371


def fill(x0, y0, x1, y1, color):
    pico2d.draw_rectangle(x0, y0, x1, y1, *color, filled=True)


def border(x0, y0, x1, y1, color):
    pico2d.draw_rectangle(x0, y0, x1, y1, *color)


def line(x0, y0, x1, y1, color):
    pico2d.draw_line(x0, y0, x1, y1, *color)


def write(font, x, y, *rows, gap=25):
    for row in rows:
        font.draw(x, y, row, INK)
        y -= gap


def page_title(heading, x, title):
    heading.draw(x, 424, title, INK)
    line(x, 398, x + COLUMN_WIDTH, 398, RULE)
    fill(x, 397, x + 45, 399, TEAL)


def note(x, bottom, top):
    fill(x, bottom, x + COLUMN_WIDTH, top, (230, 224, 198))
    fill(x, bottom, x + 2, top, TEAL)


def key(mark, x, y, width=54):
    fill(x, y - 13, x + width, y + 13, (41, 65, 64))
    line(x + 1, y - 13, x + width - 1, y - 13, BRASS)
    small, _ = control_fonts()
    small.draw(x + 9, y, mark, (249, 236, 203))


def draw_story(font, heading):
    page_title(heading, LEFT, '불이 꺼진 운하 도시')
    font.draw(LEFT, 371, '정전 이후', TEAL)
    write(font, LEFT, 340, '도시의 조명망은 그림자를 막는 방어선이었다.',
          '전력이 끊기자 다리와 전동문이 멈추고,',
          '어둠 속에서 그림자 침입자가 나타났다.',
          '주민들은 비상 조명이 남은 대피소로 피했다.')

    note(LEFT, 103, 220)
    font.draw(LEFT + 15, 194, '복구요원 Warden', TEAL)
    write(font, LEFT + 15, 164, '광검과 랜턴을 들고 도시의 전력을 되살려',
          '중앙 조명탑까지 길을 열어라.')

    page_title(heading, RIGHT, '옛 복구팀의 흔적')
    draw_prop(698, 270, 306, 'environments/repair_team_photo')
    write(font, RIGHT + 12, 143, '앞서 조명탑으로 향한 복구팀이 있었다.',
          '장비를 맡았던 정비공은 도시에 남았다.', gap=26)


def steps(font, x, rows):
    line(x + 13, 152, x + 13, 364, RULE)
    for index, (title, detail) in enumerate(rows, 1):
        y = 365 - (index - 1) * 71
        fill(x, y - 13, x + 26, y + 13, TEAL)
        body_font().draw(x + 8, y, str(index), PAPER)
        font.draw(x + 43, y, title, TEAL)
        write(font, x + 43, y - 26, detail)


def draw_mission(font, heading):
    page_title(heading, LEFT, '도시 복구 경로')
    steps(font, LEFT, (
        ('운하 주택가', '퓨즈를 설치해 출구 다리를 펼친다.'),
        ('운하 병원', '두 구역의 부품으로 비상 전원을 켠다.'),
        ('중앙 변전소', '차단기를 올려 조명탑 진입로를 연다.'),
        ('중앙 조명탑', '그림자 핵을 봉쇄해 도시를 밝힌다.'),
    ))
    page_title(heading, RIGHT, '첫 임무 · 주택가')
    steps(font, RIGHT, (
        ('골목 돌파', '오른쪽 골목의 표식 적을 처치한다.'),
        ('제어함 확인', '발판을 올라 중앙 제어함을 찾는다.'),
        ('퓨즈 확보', '옥상을 지나 동쪽 보관실로 간다.'),
        ('전력 복구', '퓨즈를 설치해 다리를 열고 건넌다.'),
    ))
    body_font().draw(RIGHT + 43, 98, 'E  퓨즈 설치 · 출구 조작', TEAL)


def draw_combat(font, heading):
    page_title(heading, LEFT, '움직임과 광검')
    controls = (
        ('←  →', '좌우 이동'),
        ('Shift', '누른 채 이동하면 달리기'),
        ('Space', '점프'),
        ('W / ↑W', '연격·공중 베기 / 올려 베기'),
        ('S', '적 뒤까지 돌진한 뒤 복귀'),
        ('D', '강공격 · 누르고 모아서 놓기'),
        ('E / Esc', '상호작용 / 일시정지'),
    )
    for index, (mark, label) in enumerate(controls):
        y = 368 - index * 40
        key(mark, LEFT, y, width=83)
        write(font, LEFT + 98, y, label)
        if index < len(controls) - 1:
            line(LEFT + 98, y - 20, LEFT + COLUMN_WIDTH, y - 20, RULE)

    page_title(heading, RIGHT, '빛으로 전투하기')
    key('Q', RIGHT, 368, width=31)
    font.draw(RIGHT + 45, 368, '섬광 · 배터리 20', TEAL)
    write(font, RIGHT, 336, '가까운 적을 맞혀 공격을 끊는다.')

    key('R', RIGHT, 292, width=31)
    font.draw(RIGHT + 45, 292, '투광기 · 배터리 50', TEAL)
    write(font, RIGHT, 260, '설치한 곳을 밝히고 적을 밀어낸다.')

    note(RIGHT, 99, 226)
    font.draw(RIGHT + 15, 202, '어둠이 남으면 침입자는 다시 나타난다.', TEAL)
    write(font, RIGHT + 15, 174, '시설에 전력을 복구하면 출현이 멈춘다.',
          '체력 3칸, 배터리 100으로 시작한다.',
          '체력이 바닥나면 안전 지점으로 복귀한다.', gap=24)


def draw_equipment(font, heading):
    page_title(heading, LEFT, '보급품과 사용법')
    items = (
        ('치료제', '체력 한 칸을 회복한다.'),
        ('공격 강화팩', '잠시 무기 피해가 커진다.'),
        ('광탄', '폭발 범위 안의 적 공격을 끊는다.'),
        ('보호막 팩', '지속 시간 중 공격 한 번을 막는다.'),
    )
    for slot, (name, detail) in enumerate(items):
        y = 372 - slot * 56
        key(str(slot + 1), LEFT, y - 7, width=28)
        draw_item(slot, LEFT + 56, y - 7, 35)
        font.draw(LEFT + 83, y, name, TEAL)
        write(font, LEFT + 83, y - 23, detail)
    note(LEFT, 90, 155)
    write(font, LEFT + 12, 136, '1~4로 선택하고 F로 사용한다.',
          '광탄은 F 유지 → 방향키 조준 → 놓기.', gap=25)

    page_title(heading, RIGHT, '출발 전 장비 점검')
    font.draw(RIGHT, 369, '보급함과 관리소', TEAL)
    write(font, RIGHT, 338, '보급함을 E로 열고 나온 물품을 줍는다.',
          '전력 조각으로 관리소에서 장비를 강화한다.',
          '침입자를 처치해 얻은 돈으로 보급품을 산다.')
    line(RIGHT, 263, RIGHT + COLUMN_WIDTH, 263, RULE)

    font.draw(RIGHT, 234, '첫 관리소에서 얻는 무기 · 광륜', TEAL)
    key('A', RIGHT, 195, width=31)
    write(font, RIGHT + 45, 195, '무기 전환')
    key('W', RIGHT, 153, width=31)
    write(font, RIGHT + 45, 153, '누른 채 방향키로 방향과 각도를 조준')
    write(font, RIGHT + 45, 127, 'W를 놓으면 광륜이 날아간다.')


def draw_discovery(font, heading):
    page_title(heading, LEFT, '골목에 남은 단서')
    font.draw(LEFT, 368, '주택가 · 숨겨진 정비실', TEAL)
    write(font, LEFT, 336, '아래 골목에서 따뜻한 작업등과',
          '낡은 간판이 보이면 철문을 살펴봐라.',
          '정비공에게서 옛 복구팀 이야기를 듣고',
          '그들이 남긴 사진과 장비를 확인할 수 있다.')
    line(LEFT, 236, LEFT + COLUMN_WIDTH, 236, RULE)

    font.draw(LEFT, 210, '병원 · 오래된 제어실', TEAL)
    write(font, LEFT, 179, '병원 어딘가에 옛 복구팀의 기록이 있다.',
          '조명탑 방호 회로의 단서도 남아 있다.')
    body_font().draw(LEFT, 104, '두 장소는 원하는 경우에 들를 수 있다.', TEAL)

    page_title(heading, RIGHT, '정비실 내부')
    image = room_background('workshop')
    width = 352
    height = width * image.h / image.w
    border(698 - width / 2 - 3, 269 - height / 2 - 3,
           698 + width / 2 + 3, 269 + height / 2 + 3, RULE)
    image.draw(698, 269, width, height)
    note(RIGHT, 98, 154)
    write(font, RIGHT + 15, 135, '주택가에 도착하면 오른쪽 골목으로 가라.',
          '화면 위에 현재 목표가 표시된다.', gap=24)


PAGE_DRAWERS = (draw_story, draw_mission, draw_combat, draw_equipment, draw_discovery)


def draw_open_book():
    # 가죽 표지, 금속 모서리와 겹친 종이 단면을 먼저 그린다.
    fill(26, 56, 936, 480, (10, 15, 17))
    fill(31, 60, 929, 481, (27, 43, 40))
    border(31, 60, 929, 481, (108, 95, 69))
    border(38, 66, 922, 475, (64, 75, 64))
    for x in (31, 913):
        for y in (60, 465):
            fill(x, y, x + 16, y + 16, (143, 106, 60))
            border(x, y, x + 16, y + 16, BRASS)
            fill(x + 6, y + 6, x + 9, y + 9, (245, 211, 149))

    for left, right in ((48, 474), (486, 912)):
        fill(left + 2, 69, right - 2, 471, (167, 145, 111))
        fill(left, 76, right, 470, PAPER)
        for y in (70, 72, 74):
            line(left + 4, y, right - 4, y, (201, 174, 130))
        border(left, 76, right, 470, RULE)
        line(left + 11, 463, right - 11, 463, (221, 202, 161))

    # 책등 가까이의 명암과 실제 제본 고리.
    for offset in range(15):
        shade = 208 + offset * 2
        color = (shade, shade - 13, shade - 35)
        line(473 - offset, 77, 473 - offset, 469, color)
        line(487 + offset, 77, 487 + offset, 469, color)
    for y in (117, 269, 420):
        fill(469, y - 3, 491, y + 3, (103, 85, 60))
        line(470, y + 2, 490, y + 2, BRASS)
        line(471, y + 1, 489, y + 1, (220, 188, 133))


def draw_chapter_bar(index, font, heading):
    heading.draw(48, 510, '복구요원 안내서', GOLD)
    font.draw(300, 510, CHAPTERS[index], MUTED)
    for chapter in range(len(CHAPTERS)):
        x = 681 + chapter * 47
        selected = chapter == index
        fill(x, 496, x + 36, 523, BRASS if selected else (20, 34, 42))
        border(x, 496, x + 36, 523, BRASS if selected else (74, 91, 94))
        body_font().draw(x + 9, 510, f'{chapter + 1:02}', INK if selected else MUTED)


def draw_field_guide(index, font, heading):
    draw_city_background(SCREEN_WIDTH, SCREEN_HEIGHT)
    with blended():
        pico2d.draw_rectangle(0, 0, SCREEN_WIDTH - 1, SCREEN_HEIGHT - 1,
                              8, 15, 22, a=202, filled=True)

    draw_chapter_bar(index, font, heading)
    draw_open_book()
    PAGE_DRAWERS[index](font, heading)

    last = index == len(CHAPTERS) - 1
    small, keys = control_fonts()
    keycap('←  →', '책장 넘기기', 49, 31, small, keys, width=62)
    keycap('ENTER', '바로 출발', 282, 31, small, keys, width=69)
    keycap('ESC', '타이틀', 506, 31, small, keys, width=56)
    fill(749, 15, 911, 47, (159, 119, 65) if last else (47, 49, 41))
    border(749, 15, 911, 47, BRASS)
    fill(758, 20, 786, 42, (43, 42, 36))
    small.draw(768, 31, 'E', PAPER)
    small.draw(797, 31, '주택가 이동' if last else '다음 장', PAPER)
