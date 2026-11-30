"""Settings and in-game reference panels."""

import pico2d

from controls_view import fonts, keycap
from game_settings import OPTION_ROWS, VOLUME_KEYS
from menu_ui import EDGE, GOLD, GREEN, MUTED, RED, TEXT, body_font, footer, header, panel


CONTROLS = (
    (
        ('← →', '이동', 'Shift를 함께 누르면 달립니다.'),
        ('Space', '점프', '조준 중에는 조준을 취소합니다.'),
        ('W', '선택한 무기로 공격', '광검은 연격·공중 베기, ↑+W는 올려 베기.'),
        ('S / D', '광검 전용 기술', 'S 왕복 베기 / D 충전 후 놓아서 강공격.'),
        ('A', '무기 전환', '획득한 광검·광륜·축전총 사이를 바꿉니다.'),
        ('E / Esc', '상호작용 / 메뉴', '가까이서 장치를 조작하고 도움말을 엽니다.'),
    ),
    (
        ('Q', '섬광', '배터리 20을 써서 적의 공격을 끊습니다.'),
        ('R', '투광기', '배터리 50을 써서 주변을 밝힙니다.'),
        ('1~4 / F', '소모품 선택·사용', '광탄은 F로 조준을 시작하고 놓아 던집니다.'),
        ('W 유지', '광륜 조준', '← → 방향 / ↑ ↓ 각도 / W를 놓으면 투척.'),
        ('W 한 번', '축전총 사격', '바라보는 방향으로 에너지탄을 발사합니다.'),
    ),
)

STAGE_GUIDE = {
    'residential': ('운하 주택가', '퓨즈를 찾아 제어함을 복구하고 다리를 건너세요.', (
        ('골목의 표식 침입자 처치', '표식이 있는 적을 쓰러뜨리면 봉쇄가 풀립니다.'),
        ('중앙 제어함에서 옥상으로', '제어함을 확인하고 발판을 따라 동쪽으로 올라가세요.'),
        ('정비실에서 퓨즈 회수', '퓨즈를 중앙 제어함에 설치한 뒤 펼쳐진 다리로 이동합니다.'),
    ), (
        ('비행형 침입자', '급강하 예고를 보고 피한 뒤 반격하세요.'),
        ('숨겨진 정비실', '골목의 작업등 근처에서 옛 복구팀의 흔적을 찾을 수 있습니다.'),
    )),
    'hospital': ('운하 병원', 'A와 B의 부품으로 병원 비상 전원을 복구하세요.', (
        ('A 의료 창고', '병동 비상 전원을 켜고 상층 창고에서 퓨즈를 회수하세요.'),
        ('B 응급 정비실', 'A 부품을 중앙에 설치해 승강대를 가동하고 모듈을 찾으세요.'),
        ('중앙 복구 장치', '두 번째 부품을 설치하고 변전소 연결 통로로 이동합니다.'),
    ), (
        ('전력과 이동', '첫 복구가 다음 경로를 엽니다. 점등된 복도를 따라가세요.'),
        ('오래된 제어실', 'B 부품을 회수한 뒤 하층에서 조명탑 방호 회로를 찾을 수 있습니다.'),
    )),
    'substation': ('중앙 변전소', '하부와 상부 차단기로 조명탑 승강기에 전력을 공급하세요.', (
        ('하부 차단기', '금색 표식 침입자를 처치하고 첫 차단기를 조작하세요.'),
        ('상부 차단기', '승강기를 타고 상부의 표식 침입자와 차단기를 찾으세요.'),
        ('조명탑 승강기', '두 차단기가 켜지면 동쪽 하강 계단을 따라 승강기로 갑니다.'),
    ), (
        ('갑각형 침입자', '후방으로 돌아가거나 충전 강공격으로 갑각을 열 수 있습니다.'),
        ('전투 사이 준비', '하부 차단기를 복구하면 승강기 아래 충전소를 쓸 수 있습니다.'),
    )),
    'tower': ('중앙 조명탑', '수호자를 쓰러뜨리고 그림자 핵을 봉쇄하세요.', (
        ('공격 뒤 빈틈 노리기', '돌진과 지면 파동은 점프로, 내려찍기와 도약 착지는 범위 밖으로 피하세요.'),
        ('체력 절반 · 전력 역류', '흰색으로 표시된 안전 구역을 따라 두 번 이동하세요.'),
        ('그림자 핵 봉쇄', '수호자 처치 후 광륜으로 봉인 고리를 끊고 단말기를 조작하세요.'),
    ), (
        ('과부하와 낙하 코일', '과부하로 갑각을 노출하거나 코일을 떨어뜨려 피해를 줄 수 있습니다.'),
        ('병원 방호 회로', '제어실에서 연결했다면 단말기로 방호벽을 펼쳐 지면 파동을 막습니다.'),
    )),
}


def background():
    pico2d.draw_rectangle(0,0,959,539,8,15,24,filled=True)


def draw_settings(game, heading):
    background()
    header(heading,'환경설정','볼륨과 화면 표시를 조절합니다.')
    font = body_font()
    for i,(key,label,detail) in enumerate(OPTION_ROWS):
        y = 396-i*43
        selected = i==game.selection
        panel(54,y-18,655,y+18,selected)
        font.draw(70,y,label,GOLD if selected else TEXT)
        value = getattr(game.settings,key)
        if key in VOLUME_KEYS:
            pico2d.draw_rectangle(320,y-3,528,y+3,*EDGE,filled=True)
            if value:
                pico2d.draw_rectangle(320,y-3,320+208*value/100,y+3,*GOLD,filled=True)
            font.draw(549,y,f'{value}%',TEXT)
        else:
            font.draw(498,y,'켜짐' if value else '꺼짐',GREEN if value else MUTED)
    for i,(x,label) in enumerate(((54,'도움말'),(352,'돌아가기')),len(OPTION_ROWS)):
        panel(x,113,x+290,153,i==game.selection)
        font.draw(x+16,133,label,GOLD if i==game.selection else TEXT)
    selected = game.selection
    panel(683,234,906,414)
    font.draw(700,388,'선택한 항목',GOLD)
    detail = OPTION_ROWS[selected][2] if selected<len(OPTION_ROWS) else 'E를 눌러 선택합니다.'
    draw_lines(font,700,353,detail,194,MUTED)
    if game.settings_notice:
        font.draw(54,99,game.settings_notice,RED)
    footer(((54,'↑ ↓','선택'),(269,'← →','값 변경'),(491,'E','확인'),(703,'ESC','뒤로')))


def draw_lines(font,x,y,text,width,color):
    row = ''
    for word in text.split():
        candidate = f'{row} {word}' if row else word
        if row and font.measure(candidate)[0]>width:
            font.draw(x,y,row,color)
            row,y = word,y-23
        else:
            row = candidate
    if row:
        font.draw(x,y,row,color)
    return y


def draw_help(game,heading):
    background()
    stage_page = game.stage is not None and game.help_page==1
    header(heading,'도움말','현재 구역의 목표와 전투 방법' if stage_page else '조작키와 장비 사용법')
    font = body_font()
    if game.stage is not None:
        for i,label in enumerate(('조작키','현재 구역')):
            x = 52+i*155
            panel(x,380,x+146,413,i==game.help_page)
            font.draw(x+14,397,label,GOLD if i==game.help_page else MUTED)
    if stage_page:
        name,goal,steps,tips = STAGE_GUIDE[game.stage.stage_id]
        heading.draw(56,346,name,TEXT)
        font.draw(56,310,goal,GOLD)
        panel(52,93,516,285)
        panel(536,93,908,285)
        small,_ = fonts()
        for x,width,rows in ((70,425,steps),(554,334,tips)):
            y = 263
            for title,body in rows:
                font.draw(x,y,title,GREEN)
                last_line = draw_lines(small,x,y-21,body,width,TEXT)
                y = min(y-51,last_line-27)
    else:
        small,keys = fonts()
        for x,column in zip((52,491),CONTROLS):
            panel(x,100,x+414,368)
            for i,(key,title,detail) in enumerate(column):
                y = 345-i*42
                keycap(key,'',x+12,y,small,keys,width=86)
                font.draw(x+114,y+5,title,GOLD)
                small.draw(x+114,y-13,detail,TEXT)
    entries = ((54,'← →','도움말 전환'),(319,'ESC','뒤로')) if game.stage is not None else ((54,'ESC','뒤로'),)
    footer(entries)
