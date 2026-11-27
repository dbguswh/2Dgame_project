"""선택 방의 실제 공간·짧은 대화와 장치 복구 반응."""
from pathlib import Path
from math import sin
import pico2d
from effects import blended,glow,segment
from item_art import draw_item
from menu_ui import body_font,panel,footer,GOLD,TEXT,MUTED,GREEN,RED

ROOT=Path(__file__).resolve().parent/'assets/images/environments'
_images={}


def clear_resources():_images.clear()


def draw_room(game,font,heading):
    room,p=game.side_room,game.player
    name='hidden_workshop' if room.kind=='workshop' else 'old_control_room'
    if name not in _images:_images[name]=pico2d.load_image(str(ROOT/(name+'.png')))
    _images[name].draw(480,270,960,540)
    # 새 실내 원화의 바닥과 실제 발 위치96을 일치시킨다.
    pico2d.draw_rectangle(0,0,959,95,17,26,32,filled=True)
    segment((0,96),(959,96),(115,121,115),2)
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
    body_font().draw(40,450,room.notice,GREEN if p.tower_support_link and room.kind=='control' else MUTED)
    body_font().draw(764,488,f'보유 금액 {p.money}G',GOLD)
    if room.service_open:
        draw_service(room,p,heading);return
    if abs(p.x-112)<=44:font.draw(55,240,'E: 원래 구역으로 복귀',GOLD)
    elif abs(p.x-776)<=52:
        font.draw(608,340,'E: 정비공과 대화' if room.kind=='workshop' else 'E: 제어 장치 복구' if not p.tower_support_link else '조명탑 연결 완료',GOLD)
    footer(((40,'← →','이동'),(260,'SPACE','점프'),(480,'E','살펴보기'),(720,'ESC','메뉴')))


def draw_service(room,p,heading):
    with blended():pico2d.draw_rectangle(0,85,959,423,7,14,22,a=243,filled=True)
    heading.draw(104,379,'강화팩 개량',GOLD)
    draw_item(1,790,306,72)
    body_font().draw(104,331,'공격 강화팩 지속시간 8초 → 12초',TEXT)
    body_font().draw(104,294,'피해 배율은 그대로 · 다음 사용부터 적용',MUTED)
    body_font().draw(104,257,'이번 플레이에서 한 번 개량 · 이후 구역에도 유지',MUTED)
    panel(104,168,460,223,room.selection==0)
    label='개량 완료' if p.boost_upgraded else '개량 30G'
    body_font().draw(128,195,label,GREEN if p.boost_upgraded else GOLD)
    panel(492,168,848,223,room.selection==1)
    body_font().draw(516,195,'대화 종료',TEXT)
    body_font().draw(104,129,room.notice,GOLD)
    footer(((104,'← →','선택'),(355,'E','확인'),(590,'ESC','대화 종료')))
