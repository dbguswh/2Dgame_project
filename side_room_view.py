"""선택 방의 실제 공간·짧은 대화와 장치 복구 반응."""
from pathlib import Path
from math import sin
import pico2d
from effects import blended,glow,segment
from carbine_view import art,draw_prop
from side_rooms import STORIES,WORKSHOP_ENTER_TIME
from menu_ui import body_font,panel,footer,GOLD,TEXT,MUTED,GREEN
from ui_text import UIFont

ROOT=Path(__file__).resolve().parent/'assets/images/environments'
_images={}
_story_font=None


def clear_resources():
    global _story_font
    _images.clear()
    if _story_font is not None:
        _story_font.close()
        _story_font=None


def story_font():
    global _story_font
    if _story_font is None:_story_font=UIFont(18)
    return _story_font


def draw_workshop_entry(game,heading):
    elapsed=game.workshop_entry_elapsed
    fade=min(1.,elapsed/.20,max(0.,(WORKSHOP_ENTER_TIME-elapsed)/.25))
    with blended():
        pico2d.draw_rectangle(0,0,959,539,8,13,21,a=round(255*fade),filled=True)
    if fade<.65:return
    # 화면 가운데에 목적지를 먼저 보여준 뒤 실제 방으로 이어진다.
    body_font().draw(428,319,'운하 주택가',MUTED)
    heading.draw(398,276,'숨겨진 정비실',GOLD)
    segment((329,237),(631,237),(130,97,59),1)
    with blended():glow(480,237,18,(231,174,92),alpha=70,squash=.30)


def room_background(kind):
    name='hidden_workshop' if kind=='workshop' else 'old_control_room'
    if name not in _images:_images[name]=pico2d.load_image(str(ROOT/(name+'.png')))
    return _images[name]


def draw_room(game,font,heading):
    room,p=game.side_room,game.player
    room_background(room.kind).draw(480,270,960,540)
    # 새 실내 원화의 바닥과 실제 발 위치96을 일치시킨다.
    pico2d.draw_rectangle(0,0,959,95,17,26,32,filled=True)
    segment((0,96),(959,96),(115,121,115),2)
    if room.kind=='workshop':
        with blended():glow(480,305,79,(218,168,100),alpha=35)
        draw_prop(480,305,145,'environments/repair_team_photo')
        panel(586,219,694,281)
        draw_prop(640,251,82)
        with blended():glow(640,251,28,(223,171,92),alpha=24)
    if room.kind=='control':
        live=p.tower_support_link
        progress=1 if live else (room.repair_elapsed or 0)/1.1
        for i in range(12):
            x=650+(i%6)*29;y=252-(i//6)*25
            color=(124,223,193) if (i+1)/12<=progress else (65,80,78)
            pico2d.draw_circle(x,y,3,*color,filled=True)
            if (i+1)/12<=progress:
                with blended():glow(x,y,7,color,alpha=75)
        if progress>0:
            with blended():glow(755,205,43,(116,214,206),alpha=45*progress)
            nodes=((360,337),(396,337),(396,365),(445,365),(490,365),(490,390),(548,390))
            for i,(nx,ny) in enumerate(nodes):
                if (i+1)/len(nodes)>progress:continue
                with blended():
                    pulse=.65+.35*sin(room.elapsed*4-i*.7)
                    glow(nx,ny,7,(126,221,184),alpha=95*pulse)
                    pico2d.draw_circle(nx,ny,2,174,243,203,filled=True)
    p.draw(0)
    with blended():pico2d.draw_rectangle(0,424,959,539,8,15,23,a=220,filled=True)
    heading.draw(40,490,room.title,GOLD)
    if not room.service_open:
        body_font().draw(40,450,room.notice,GREEN if p.tower_support_link and room.kind=='control' else MUTED)
    body_font().draw(764,488,f'보유 금액 {p.money}G',GOLD)
    if room.service_open:
        draw_service(room,p,heading);return
    if abs(p.x-112)<=44:font.draw(55,240,'E: 원래 구역으로 복귀',GOLD)
    elif room.kind=='workshop' and abs(p.x-480)<=44:
        from controls_view import keycap,fonts
        small,keys=fonts()
        panel(406,373,554,402)
        keycap('E','사진 보기',415,388,small,keys,width=28)
    elif room.kind=='workshop' and abs(p.x-640)<=44:font.draw(548,323,'E: 보관 무기',GOLD)
    elif abs(p.x-776)<=52:
        font.draw(608,340,'E: 정비공과 대화' if room.kind=='workshop' else 'E: 중앙 관리 기록',GOLD)
    footer(((40,'← →','이동'),(260,'SPACE','점프'),(480,'E','살펴보기'),(720,'ESC','메뉴')))


def draw_service(room,p,heading):
    if room.panel=='photo':
        draw_photo(heading)
        return
    with blended():pico2d.draw_rectangle(0,85,959,423,7,14,22,a=243,filled=True)
    if room.panel=='mechanic':
        draw_mechanic(room,heading)
        return
    if room.panel in STORIES:
        title,pages=STORIES[room.panel]
        heading.draw(104,379,title,GOLD)
        if room.panel=='relic':draw_prop(781,365,104)
        pico2d.draw_line(104,344,856,344,62,79,94)
        for y,line in zip((300,260),pages[room.page]):story_font().draw(104,y,line,TEXT)
        body_font().draw(104,139,f'{room.page+1} / {len(pages)}',MUTED)
        label=('다음 기록' if room.panel=='grid' else '다음 대화') if room.page+1<len(pages) else '확인·회로 복구' if room.panel=='grid' and not p.tower_support_link else '확인'
        footer(((104,'E',label),(590,'ESC','닫기')))
        return
    if room.panel=='acquired':
        heading.draw(104,379,'새 무기 복원 완료',GOLD)
        draw_prop(480,307,192)
        body_font().draw(240,237,'축전총  ·  배터리로 직선 에너지탄 발사',TEXT)
        body_font().draw(240,199,'W 사격  /  A 무기 전환  /  발사당 배터리 8',GOLD)
        body_font().draw(240,145,'확인하면 축전총을 장착합니다',GREEN)
        footer(((240,'E','장착하고 계속'),(590,'ESC','장착하고 닫기')))
        return
    heading.draw(104,379,'축전총 복원',GOLD)
    draw_prop(790,306,112)
    body_font().draw(104,331,'옛 복구팀이 사용하던 장비를 다시 손봅니다',TEXT)
    body_font().draw(104,294,'피해 30 · 배터리 8 · 사거리 320px',MUTED)
    body_font().draw(104,257,'발사 간격 0.45초 · 첫 적 또는 벽에서 정지',MUTED)
    panel(104,168,460,223,room.selection==0)
    label='복원 완료' if p.carbine_unlocked else '복원 40G'
    body_font().draw(128,195,label,GREEN if p.carbine_unlocked else GOLD)
    panel(492,168,848,223,room.selection==1)
    body_font().draw(516,195,'나중에',TEXT)
    body_font().draw(104,129,room.notice,GOLD)
    footer(((104,'← →','선택'),(355,'E','확인'),(590,'ESC','대화 종료')))


def draw_photo(heading):
    pico2d.draw_rectangle(0,0,959,539,9,14,21,filled=True)
    with blended():
        glow(480,309,260,(151,101,50),alpha=42,squash=.65)
    title,pages=STORIES['photo']
    heading.draw(212,508,title,GOLD)
    draw_prop(480,298,536,'environments/repair_team_photo')
    for y,line in zip((89,66),pages[0]):story_font().draw(212,y,line,TEXT)
    footer(((212,'E','확인'),(564,'ESC','닫기')),y=20)


def draw_mechanic(room,heading):
    title,pages=STORIES['mechanic']
    heading.draw(72,373,title,GOLD)
    segment((72,337),(566,337),(76,88,96),1)
    for y,line in zip((286,247),pages[room.page]):story_font().draw(72,y,line,TEXT)
    body_font().draw(72,140,f'{room.page+1} / {len(pages)}',MUTED)
    panel(612,117,898,410)
    with blended():glow(756,263,126,(220,166,91),alpha=54,squash=1.03)
    name='environments/workshop_mechanic_portrait'
    data,_=art(name)
    _,_,width,height=data['rect']
    draw_prop(755,272,min(263,247*width/height),name)
    segment((635,145),(875,145),(96,78,57),1)
    body_font().draw(731,130,'정비공',GOLD)
    label='다음 대화' if room.page+1<len(pages) else '확인'
    footer(((72,'E',label),(330,'ESC','닫기')))
