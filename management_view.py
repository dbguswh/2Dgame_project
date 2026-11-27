"""도시 지도와 관리소의 코어 강화·선택 보급 구매 화면."""

from math import cos, sin, pi

import pico2d

from effects import blended, glow, polygon, segment
from item_art import draw_item
from upgrades import (CORE_UPGRADES, FOCUS, SPREAD, SUPPLY_OFFERS,
                      SUPPLY_START, MAP_SELECTION, DEPART_SELECTION, STAGE_PREPARATIONS)
from inventory import STACK_LIMIT
from menu_ui import header,footer,panel,body_font,TEXT,MUTED,GOLD,GREEN,RED,EDGE


def draw_background(game):
    camera_x = max(0, game.stage.width - 960)
    game.stage.draw(camera_x, 960, 540)
    with blended():
        pico2d.draw_rectangle(0, 0, 959, 539, 7, 13, 23, a=232, filled=True)



def upgrade_names(player):
    return ' · '.join(u.name for u in CORE_UPGRADES if u.key in player.core_upgrades) or '없음'


def draw_city_map(game,font,heading):
    draw_background(game)
    p=game.player;body=body_font()
    header(heading,'도시 지도',f'{game.stage.name} 복구 완료',p.fragments,p.money)
    done=game.completed_stage_ids
    for left,right,lit in ((140,365,'residential' in done),(365,590,'hospital' in done),(590,815,'substation' in done)):
        segment((left,317),(right,317),GOLD if lit else EDGE,width=2)
    for x,stage_id,label in ((140,'residential','주택가'),(365,'hospital','병원'),(590,'substation','변전소'),(815,'tower','조명탑')):
        completed=stage_id in done;next_stage=stage_id==game.stage.next_stage_id
        color=GREEN if completed else GOLD if next_stage else EDGE
        with blended():
            if completed or next_stage:glow(x,317,35,color,alpha=55)
        pico2d.draw_circle(x,317,22,*color)
        pico2d.draw_circle(x,317,17,11,20,31,filled=True)
        if completed:
            segment((x-9,317),(x-2,310),color,3)
            segment((x-2,310),(x+10,324),color,3)
        else:pico2d.draw_circle(x,317,4,*color,filled=True)
        heading.draw(x-(39 if len(label)==3 else 26),255,label,TEXT if completed or next_stage else MUTED)
        body.draw(x-32,219,'복구 완료' if completed else '다음 구역' if next_stage else '진입 대기',color)
    pico2d.draw_line(52,178,908,178,*EDGE)
    body.draw(52,139,f'현재 강화  {upgrade_names(p)}',TEXT)
    body.draw(52,109,'보급품·전력 조각·돈은 다음 구역으로 이월됩니다.',MUTED)
    for slot,amount in enumerate(p.inventory.counts):
        x=624+slot*76
        draw_item(slot,x,132,28)
        body.draw(x+22,132,str(amount),TEXT)
    footer(((52,'E','관리소'),(300,'ESC','완료 화면')))


def draw_upgrade_icon(index, x, y):
    with blended():
        glow(x, y, 37, (195, 175, 114), alpha=65)
        if index == 0:
            for offset in (-17, 7):
                pico2d.draw_rectangle(x+offset, y-20, x+offset+11, y+20, 88, 119, 126, filled=True)
                pico2d.draw_rectangle(x+offset, y-20, x+offset+11, y+20, 173, 207, 207)
                for dy in (-12, -3, 6):
                    pico2d.draw_rectangle(x+offset+3, y+dy, x+offset+8, y+dy+5, 224, 217, 151, filled=True)
        elif index == 1:
            polygon(((x-25, y-17), (x+28, y), (x-25, y+17)), (222, 206, 155), alpha=48)
            segment((x-25, y), (x+28, y), (248, 227, 174), 3)
            pico2d.draw_circle(x-17, y, 13, 185, 173, 129)
            pico2d.draw_circle(x-17, y, 7, 249, 229, 168, filled=True)
        else:
            for radius, alpha in ((13, 235), (23, 170), (33, 100)):
                pico2d.draw_circle(x, y, radius, 248, 219, 147, a=alpha)
            glow(x, y, 12, (255, 231, 170), alpha=200)
            for i in range(6):
                angle=i*pi/3
                segment((x+cos(angle)*14,y+sin(angle)*14),
                        (x+cos(angle)*33,y+sin(angle)*33), (186, 169, 123), 1)


def draw_management(game, font, heading):
    draw_background(game)
    p,visit=game.player,game.management_visit
    body=body_font()
    header(heading,'출발 준비',f'현재 강화  {upgrade_names(p)}  ·  방문당 강화 최대 1종',p.fragments,p.money)
    from stage_preview import draw_preview
    draw_preview(game.stage.next_stage_id,52,326,232,96)
    body.draw(310,400,f'다음 구역  {game.stage.destination_name}',GOLD)
    feature,tip=STAGE_PREPARATIONS.get(game.stage.next_stage_id,('도시 복구',''))
    body.draw(310,373,feature,TEXT)
    tips=(('A 병동: 근접 전투 · B 정비실: 혼합 전투',
           '엄폐와 조명으로 공간을 확보하세요.') if game.stage.next_stage_id=='hospital' else
          ('갑각형의 공격 뒤 청록색 노출에 반격하세요.',
           '보스실 장치는 유리할 때 선택해 사용하세요.'))
    for y,text in zip((347,322),tips):body.draw(310,y,text,MUTED)
    descriptions=('배터리 100 → 140','섬광 사거리 160 → 200','조명 반경 160 → 200')
    for index,upgrade in enumerate(CORE_UPGRADES):
        x=52+index*288;selected=index==game.selection;owned=upgrade.key in p.core_upgrades
        panel(x,248,x+270,310,selected)
        body.draw(x+18,296,upgrade.name,GOLD if selected else TEXT)
        body.draw(x+18,278,descriptions[index],MUTED)
        reason=visit.blocked_reason(p,index)
        label='적용 완료' if owned else '이번 방문 강화 완료' if visit.completed else '전력 조각 2개'
        body.draw(x+18,260,label,GREEN if owned else MUTED if reason else GOLD)
    for index,offer in enumerate(SUPPLY_OFFERS):
        x=52+(index%2)*288; bottom=176 if index<2 else 108
        selected=game.selection==SUPPLY_START+index
        panel(x,bottom,x+270,bottom+58,selected)
        draw_item(offer.slot,x+29,bottom+29,34)
        body.draw(x+57,bottom+40,f'{offer.name}  {p.inventory.counts[offer.slot]}/{STACK_LIMIT}',GOLD if selected else TEXT)
        reason=visit.supply_blocked_reason(p,index)
        label='수량 최대' if p.inventory.counts[offer.slot]>=STACK_LIMIT else '돈 부족' if reason else f'{p.attack_boost_duration:g}초 무기 ×1.5' if offer.slot==1 else offer.description[0]
        body.draw(x+57,bottom+15,label,RED if reason else MUTED)
        body.draw(x+208,bottom+15,f'{offer.cost}G',GOLD)
    panel(628,108,758,234,game.selection==MAP_SELECTION)
    body.draw(644,205,'도시 지도',GOLD if game.selection==MAP_SELECTION else TEXT)
    body.draw(644,176,'진행 확인',MUTED)
    body.draw(644,134,'E 지도',GREEN)
    panel(774,108,908,234,game.selection==DEPART_SELECTION)
    destination='병원' if game.stage.next_stage_id=='hospital' else '변전소'
    body.draw(788,205,f'{destination} 출발',GOLD if game.selection==DEPART_SELECTION else TEXT)
    body.draw(788,176,'구매 없이 가능',GREEN)
    body.draw(788,134,'E 출발',GREEN)
    body.draw(52,92,visit.notice,GOLD)
    action='강화 구매' if game.selection<SUPPLY_START else '보급 구매' if game.selection<MAP_SELECTION else '지도 보기' if game.selection==MAP_SELECTION else '출발'
    footer(((52,'← →','항목 선택'),(300,'E',action),(548,'ESC','도시 지도')))
