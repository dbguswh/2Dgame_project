"""타이틀에서 읽는 복구요원 안내서의 두 쪽짜리 지면."""

import pico2d

from carbine_view import draw_prop
from controls_view import fonts as control_fonts, keycap
from field_guide import CHAPTERS
from item_art import draw_item
from menu_ui import body_font, GOLD, MUTED
from side_room_view import room_background

PAPER = (236, 225, 201)
INK = (38, 42, 45)
SUBHEAD = (87, 56, 32)
DIVIDER = (175, 147, 109)
LEFT, RIGHT = 83, 526


def write(x, y, *rows, gap=27):
    font = body_font()
    for row in rows:
        font.draw(x,y,row,INK)
        y -= gap


def section(x,y,label,*rows):
    body_font().draw(x,y,label,SUBHEAD)
    write(x,y-31,*rows)


def paper_title(heading,x,text):
    heading.draw(x,425,text,INK)
    pico2d.draw_line(x,398,x+346,398,*DIVIDER)


def key_row(x,y,key,label):
    pico2d.draw_rectangle(x,y-12,x+74,y+12,218,201,169,filled=True)
    pico2d.draw_rectangle(x,y-12,x+74,y+12,166,142,105)
    small,_ = control_fonts()
    small.draw(x+8,y,key,SUBHEAD)
    body_font().draw(x+88,y,label,INK)


def draw_story(heading):
    paper_title(heading,LEFT,'불이 꺼진 운하 도시')
    section(LEFT,367,'정전 이후',
            '운하의 가로등과 조명탑은',
            '그림자가 새어 나오는 균열을 억제했다.',
            '도시가 정전되자 다리와 문이 멈췄고,',
            '어두워진 거리에는 침입자가 나타났다.')
    section(LEFT,218,'복구요원 Warden',
            '주민들은 비상 전력이 남은 대피소에 있다.',
            '너는 광검과 랜턴을 든 현장 복구요원이다.',
            '비상 전원을 연결해 조명탑까지 길을 열어라.')
    paper_title(heading,RIGHT,'옛 복구팀의 흔적')
    draw_prop(697,278,304,'environments/repair_team_photo')
    write(RIGHT,149,'조명망을 지키던 옛 복구팀이 있었다.',
          '그들은 먼저 조명탑으로 향했다.',
          '팀의 정비공은 아직 도시에 남아 있다.',gap=22)


def draw_mission(heading):
    paper_title(heading,LEFT,'복구 경로')
    route = (
        ('운하 주택가','퓨즈로 가로등을 켜고 출구 다리를 연다.'),
        ('운하 병원','두 구역의 부품으로 비상 전원을 연결한다.'),
        ('중앙 변전소','차단기를 올려 조명탑으로 가는 길을 연다.'),
        ('중앙 조명탑','그림자 핵을 봉쇄하고 도시를 다시 밝힌다.'),
    )
    for index,(name,detail) in enumerate(route,1):
        y=372-(index-1)*72
        pico2d.draw_rectangle(LEFT,y-12,LEFT+27,y+11,215,197,161,filled=True)
        body_font().draw(LEFT+9,y,str(index),SUBHEAD)
        section(LEFT+41,y,name,detail)
    paper_title(heading,RIGHT,'첫 임무')
    section(RIGHT,371,'주택가의 다리를 열어라.',
            '시작 지점은 왼쪽 대피소 앞이다.',
            '오른쪽으로 가서 표식 침입자를 처치하고,',
            '발판을 올라 중앙 제어함부터 찾는다.')
    section(RIGHT,234,'퓨즈를 가져와 설치',
            '동쪽 퓨즈 보관실에서 퓨즈를 회수한다.',
            '중앙 제어함으로 돌아가 E로 설치한다.',
            '불이 켜지면 다리를 건너 출구에서 E.')


def draw_combat(heading):
    paper_title(heading,LEFT,'움직임과 광검')
    controls=(('← / →','좌우 이동'),('Shift','누른 채 이동하면 달리기'),
              ('Space','점프'),('W / ↑+W','광검 연격·공중 베기 / 올려 베기'),
              ('S','광검으로 적 뒤까지 돌진하고 복귀'),
              ('D','광검 충전 강공격 · 모아서 놓기'),
              ('E / Esc','상호작용 / 일시정지'))
    for index,(key,label) in enumerate(controls):
        key_row(LEFT,370-39*index,key,label)
    paper_title(heading,RIGHT,'빛과 배터리')
    key_row(RIGHT,370,'Q','섬광 · 배터리 20')
    write(RIGHT,337,'정면의 가까운 적을 맞혀 공격을 끊는다.')
    key_row(RIGHT,285,'R','투광기 · 배터리 50')
    write(RIGHT,251,'주변에 빛을 켜 적을 밀어내고 길을 확보한다.',
          '어둠이 남으면 처치한 적도 다시 출현한다.',
          '시설에 전력을 복구하면 출현이 멈춘다.')
    write(RIGHT,144,'체력 3칸과 배터리 100으로 출발한다.',
          '체력이 바닥나면 안전 지점으로 돌아온다.',gap=22)


def draw_equipment(heading):
    paper_title(heading,LEFT,'보급품과 사용법')
    items=(('치료제','체력 한 칸을 회복한다.'),('공격 강화팩','잠시 무기 피해가 커진다.'),
           ('광탄','던져 주변 적의 공격을 끊는다.'),('보호막 팩','짧은 시간 동안 적 공격 한 번을 막는다.'))
    for slot,(name,detail) in enumerate(items):
        y=371-slot*58
        draw_item(slot,LEFT+17,y-10,31)
        body_font().draw(LEFT+44,y,f'{slot+1}  {name}',SUBHEAD)
        write(LEFT+44,y-24,detail)
    write(LEFT,128,'1~4로 고르고 F로 사용한다.',
          '광탄은 F를 누르고 방향키로 조준한 뒤 놓는다.',gap=23)
    paper_title(heading,RIGHT,'관리소와 무기')
    section(RIGHT,371,'다음 구역으로 떠나기 전',
            '보급함을 E로 열고 나온 물품을 줍는다.',
            '관리소에서는 전력 조각으로 장비를 강화하고',
            '처치로 얻은 돈으로 보급품을 살 수 있다.')
    section(RIGHT,232,'광륜과 무기 전환',
            '첫 관리소에서 광륜을 얻는다.',
            'A로 무기를 바꾸고, 광륜은 W로 조준한다.',
            '방향키로 방향과 각도를 맞춘 뒤 W를 놓는다.')


def draw_discovery(heading):
    paper_title(heading,LEFT,'골목에 남은 단서')
    section(LEFT,369,'숨겨진 정비실',
            '주택가 아래 골목에서 따뜻한 작업등과',
            '낡은 간판을 발견하면 철문을 살펴봐라.',
            '옛 복구팀을 기억하는 정비공과',
            '그들이 남긴 사진과 장비를 만날 수 있다.')
    section(LEFT,213,'오래된 제어실',
            '병원에는 정전의 이유를 남긴 방이 있다.',
            '복구 중에 낡은 설비와 기록을 찾아봐라.',
            '두 장소는 원할 때 들르는 선택 탐험이다.')
    paper_title(heading,RIGHT,'출발 준비')
    image=room_background('workshop')
    image.draw(698,273,344,344*image.h/image.w)
    write(RIGHT,147,'처음에는 오른쪽 골목의 표식 적을 확인해라.',
          '화면 위에 지금 해결할 목표가 표시된다.',gap=24)


PAGE_DRAWERS=(draw_story,draw_mission,draw_combat,draw_equipment,draw_discovery)


def draw_field_guide(index,heading):
    pico2d.draw_rectangle(0,0,959,539,11,17,25,filled=True)
    heading.draw(49,498,'복구요원 안내서',GOLD)
    body_font().draw(308,498,CHAPTERS[index],MUTED)
    body_font().draw(847,498,f'{index+1} / {len(CHAPTERS)}',GOLD)
    # 덮개·종이 단면·책등은 지면 콘텐츠와 분리해 항상 같은 위치에 둔다.
    pico2d.draw_rectangle(44,69,916,473,50,37,32,filled=True)
    pico2d.draw_rectangle(44,69,916,473,144,108,66)
    pico2d.draw_rectangle(52,77,908,467,190,162,122,filled=True)
    pico2d.draw_rectangle(54,84,906,467,*PAPER,filled=True)
    for offset in range(10):
        shade=219+offset
        pico2d.draw_line(475-offset,86,475-offset,466,shade,shade-14,shade-34)
        pico2d.draw_line(484+offset,86,484+offset,466,shade,shade-14,shade-34)
    pico2d.draw_rectangle(476,84,483,467,184,155,115,filled=True)
    PAGE_DRAWERS[index](heading)

    small,keys=control_fonts()
    y=34
    keycap('← / →','책장 넘기기',58,y,small,keys,width=59)
    last=index==len(CHAPTERS)-1
    keycap('E','주택가 입장' if last else '다음 장',285,y,small,keys,width=39)
    keycap('ENTER','바로 시작',490,y,small,keys,width=61)
    keycap('ESC','타이틀',730,y,small,keys,width=52)
