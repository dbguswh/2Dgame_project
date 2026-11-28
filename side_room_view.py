"""선택 방의 실제 공간·짧은 대화와 장치 복구 반응."""
from pathlib import Path
import pico2d
from effects import blended,glow,segment
from carbine_view import art,draw_prop
from side_rooms import (STORIES,ROOM_ENTER_TIME,CONTROL_ARCHIVE_X,CONTROL_RELAY_X,
                        CIRCUIT_REPAIR_TIME)
from menu_ui import body_font,panel,footer,GOLD,TEXT,MUTED,GREEN
from ui_text import UIFont
from controls_view import fonts,keycap
from defense_view import draw_mark,LIVE,OFFLINE,WARNING,EFFECT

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


def draw_room_entry(game,heading):
    elapsed=game.room_entry_elapsed
    fade=min(1.,elapsed/.20,max(0.,(ROOM_ENTER_TIME-elapsed)/.25))
    with blended():
        pico2d.draw_rectangle(0,0,959,539,8,13,21,a=round(255*fade),filled=True)
    if fade<.65:return
    # 화면 가운데에 목적지를 먼저 보여준 뒤 실제 방으로 이어진다.
    control=game.room_entry_kind=='control'
    color=LIVE if control else GOLD
    body_font().draw(428,319,'운하 병원' if control else '운하 주택가',MUTED)
    heading.draw(398,276,'오래된 제어실' if control else '숨겨진 정비실',color)
    segment((329,237),(631,237),color,1)
    with blended():glow(480,237,18,color,alpha=70,squash=.30)


def room_background(kind):
    name='hidden_workshop' if kind=='workshop' else 'defense_control_room'
    if name not in _images:_images[name]=pico2d.load_image(str(ROOT/(name+'.png')))
    return _images[name]


def draw_room(game,font,heading):
    room,p=game.side_room,game.player
    near_relay = room.kind=='control' and abs(p.x-CONTROL_RELAY_X)<=52
    transfer_progress = None
    if near_relay:
        if room.repair_elapsed is not None:
            transfer_progress = room.repair_elapsed / CIRCUIT_REPAIR_TIME
        elif room.link_finished_at is not None and room.elapsed-room.link_finished_at<1.5:
            transfer_progress = 1.0
    room_background(room.kind).draw(480,284 if room.kind=='control' else 270,960,540)
    # 새 실내 원화의 바닥과 실제 발 위치96을 일치시킨다.
    pico2d.draw_rectangle(0,0,959,95,17,26,32,filled=True)
    segment((0,96),(959,96),(115,121,115),2)
    if room.kind=='workshop':
        with blended():glow(480,305,79,(218,168,100),alpha=35)
        draw_prop(480,305,145,'environments/repair_team_photo')
        panel(586,219,694,281)
        draw_prop(640,251,82)
        with blended():glow(640,251,28,(223,171,92),alpha=24)
    elif room.kind=='control':draw_control_room(room,p)
    p.draw(0)
    with blended():pico2d.draw_rectangle(0,424,959,539,8,15,23,a=220,filled=True)
    heading.draw(40,490,room.title,GOLD)
    if not room.service_open and transfer_progress is None:
        body_font().draw(40,450,room.notice,GREEN if p.tower_support_link and room.kind=='control' else MUTED)
    if room.kind=='workshop':body_font().draw(764,488,f'보유 금액 {p.money}G',GOLD)
    if room.service_open:
        draw_service(room,p,heading);return
    if transfer_progress is not None:
        draw_circuit_transfer(transfer_progress,heading)
    elif near_relay and p.motion.on_ground:
        draw_defense_hint(p,heading)
    if abs(p.x-112)<=44:font.draw(55,240,'E: 원래 구역으로 복귀',GOLD)
    elif room.kind=='workshop' and abs(p.x-480)<=44:
        small,keys=fonts()
        panel(406,373,554,402)
        keycap('E','사진 보기',415,388,small,keys,width=28)
    elif room.kind=='workshop' and abs(p.x-640)<=44:font.draw(548,323,'E: 보관 무기',GOLD)
    elif room.kind=='workshop' and abs(p.x-776)<=52:font.draw(608,340,'E: 정비공과 대화',GOLD)
    footer(((40,'← →','이동'),(260,'SPACE','점프'),(480,'E','살펴보기'),(720,'ESC','메뉴')))


def draw_control_room(room,player):
    progress=1 if player.tower_support_link else (room.repair_elapsed or 0)/CIRCUIT_REPAIR_TIME
    plate=(398,445,523)
    with blended():
        if progress<1:
            pico2d.draw_rectangle(635,97,939,309,8,23,29,a=round(60*(1-progress)),filled=True)
        for index,x in enumerate((657,693,731,767,811,865)):
            color=LIVE if progress>index/6 else OFFLINE
            pico2d.draw_circle(x,299,3,*color,filled=True)
            if progress>index/6:glow(x,299,12,color,alpha=105)
        for index,x in enumerate(plate,1):
            if progress<index/len(plate):continue
            glow(x,381,29,LIVE,alpha=92)
            draw_mark(x,381,LIVE)

    small,keys=fonts()
    archive=abs(player.x-CONTROL_ARCHIVE_X)<=46 and not room.service_open
    relay=abs(player.x-CONTROL_RELAY_X)<=52 and not room.service_open and room.repair_elapsed is None
    panel(353,321,500,351,archive)
    panel(675,322,879,352,relay)
    if archive:keycap('E','복구팀 기록 읽기',361,336,small,keys,width=23)
    else:small.draw(366,336,'복구팀 기록대',GOLD)
    draw_mark(693,337,LIVE if player.tower_support_link else WARNING)
    if player.tower_support_link:small.draw(708,337,'방호벽 전원 연결됨',LIVE)
    elif relay and 'grid_record' in player.story_records:
        small.draw(708,337,'조명탑 방호 제어기',GOLD)
    else:small.draw(708,337,'조명탑 방호 제어기',MUTED)


def draw_defense_hint(player,heading):
    panel(409,128,709,292)
    draw_mark(433,265,LIVE if player.tower_support_link else GOLD,scale=1.5)
    heading.draw(453,264,'조명탑 방호벽',TEXT)
    story_font().draw(432,225,EFFECT,LIVE)
    body_font().draw(432,197,'최종전 시도당 한 번 사용',MUTED)
    segment((429,175),(689,175),(75,110,112),1)
    if player.tower_support_link:
        body_font().draw(432,151,'최종전 방호 단말기에서 E',LIVE)
    elif 'grid_record' in player.story_records:
        small,keys=fonts()
        keycap('E','전원 연결',432,151,small,keys,width=29)
    else:
        body_font().draw(432,151,'중앙 기록대부터 확인하세요',GOLD)


def draw_circuit_transfer(progress,heading):
    connected=progress>=1
    with blended():
        pico2d.draw_rectangle(0,93,959,423,8,18,25,a=136,filled=True)
    panel(217,185,725,421,True)
    heading.draw(245,389,'조명탑 방호벽 연결 완료' if connected else '조명탑으로 전력 전송 중',
                 LIVE if connected else TEXT)
    segment((245,365),(696,365),(76,110,110),1)

    # 실제 전송 방향을 두 시설 사이의 분리된 배선과 접점으로 보여 준다.
    start, joint, end, wire_y=318,470,622,314
    dark=(68,101,111)
    segment((start,wire_y),(joint-6,wire_y),dark,4)
    segment((joint+6,wire_y),(end,wire_y),dark,4)
    tip=start+(end-start)*max(0,min(1,progress))
    segment((start,wire_y),(min(tip,joint-6),wire_y),LIVE,3)
    if tip>=joint:
        segment((joint-6,wire_y),(joint+6,wire_y),LIVE,3)
        segment((joint+6,wire_y),(max(tip,joint+6),wire_y),LIVE,3)
    with blended():
        glow(tip,wire_y,23,LIVE,alpha=150,squash=.8)
        if connected:glow(end,wire_y,35,LIVE,alpha=100)
    for x,color in ((start,LIVE),(joint,LIVE if tip>=joint else WARNING),(end,LIVE if connected else OFFLINE)):
        pico2d.draw_circle(x,wire_y,7,*color,filled=True)
        pico2d.draw_circle(x,wire_y,3,16,36,43,filled=True)
    segment((start-10,341),(start+10,341),LIVE,4)
    segment((start,331),(start,351),LIVE,4)
    draw_mark(end,341,LIVE if connected else OFFLINE,scale=1.7)
    body_font().draw(284,279,'운하 병원',TEXT)
    body_font().draw(575,279,'중앙 조명탑',TEXT)
    story_font().draw(246,224,EFFECT if connected else '전력이 끊겼던 구간을 다시 잇고 있습니다.',LIVE)
    if connected:body_font().draw(482,224,'최종전 방호 단말기에서 E',TEXT)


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
        if room.panel=='grid':
            title=('중앙 차단 승인','복구팀의 마지막 교전')[room.page]
            body_font().draw(104,314,title,LIVE)
            draw_mark(822,379,LIVE)
        rows=(273,234) if room.panel=='grid' else (300,260)
        for y,line in zip(rows,pages[room.page]):story_font().draw(104,y,line,TEXT)
        if room.panel=='grid' and room.page==len(pages)-1 and not p.tower_support_link:
            segment((104,198),(856,198),(65,96,100),1)
            story_font().draw(104,174,'오른쪽 제어기에서 전원을 연결하세요.',LIVE)
        body_font().draw(104,139,f'{room.page+1} / {len(pages)}',MUTED)
        label=('다음 기록' if room.panel=='grid' else '다음 대화') if room.page+1<len(pages) else '확인'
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
