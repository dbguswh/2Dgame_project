"""현재 목적지 하나, 구역별 복구 상태, 필수/선택 표식을 나눠 그린다."""
from math import sin
import pico2d
from controls_view import fonts
from effects import blended,glow,segment

GOLD=(242,204,128)
CYAN=(134,205,218)
GREEN=(149,224,177)
NAMES={'A':'의료 창고','B':'응급 정비실'}


def circuit_status(stage,key):
    if stage.fixture_powered or stage.installed[key]:return '복구 완료 · 생성 종료'
    if stage.parts[key]:return '중앙 설치 대기' if stage.returned[key] else '부품 운반 · 복도 정전'
    return '탐색 중 · 진입 전원' if stage.powered_circuit==key else '미복구'


def plate(font,x,y,text,color,width):
    with blended():
        pico2d.draw_rectangle(x,y-13,x+width,y+13,9,20,28,a=230,filled=True)
        pico2d.draw_line(x,y-13,x,y+13,*color,a=230)
    font.draw(x+10,y,text,color)


def draw_labels(stage,font,camera_x):
    small,_=fonts()
    if stage.record_time>0:
        plate(small,24,363,'시설 기록: 정전의 원인은 그림자 핵이다.',(201,208,198),410)


def draw_guidance(stage,player,camera_x):
    from hospital_access_view import draw_exit_labels
    small,_=fonts()
    draw_exit_labels(stage,small,camera_x,player)
    if stage.fixture_powered:return
    from hospital_ward_view import draw_signals
    draw_signals(stage,player,camera_x)
    from hospital_wayfinding import draw_path_signals,draw_part_station
    draw_path_signals(stage,player,camera_x)
    for key in ('A','B'):draw_part_station(stage,key,camera_x,signals=True,player=player)
    if stage.controls_locked:return
    wx,y,_=stage.navigation_target(player)
    x=wx-camera_x
    color=GREEN if stage.fixture_powered else GOLD
    if 16<x<944:
        is_part=not stage.carried_key and not stage.fixture_powered and (wx,y)==(stage.part_positions[stage.circuit][0],stage.part_positions[stage.circuit][1]-16)
        is_ward=(wx,y)==stage.ward.power_position
        top=min(412,y+(121 if is_part else 115 if is_ward else 49)+sin(stage.visual_time*4)*3)
        with blended():
            glow(x,top-7,15,color,alpha=65,squash=.7)
            for dy in (0,6):
                segment((x-7,top+dy),(x,top-6+dy),color,2)
                segment((x,top-6+dy),(x+7,top+dy),color,2)
    if stage.carried_key:
        sx,sy=stage.fixture_position[0]-camera_x,stage.fixture_position[1]
        if -50<sx<1010:
            with blended():glow(sx,sy+75,38,GOLD,alpha=75+sin(stage.visual_time*3)*12,squash=1.4)
    for box in stage.supply_boxes:
        bx=box.x-camera_x
        if not box.opened and 16<bx<944:
            with blended():
                glow(bx,box.feet_y+22,19,CYAN,alpha=35)
                pico2d.draw_line(bx-8,box.feet_y+44,bx+8,box.feet_y+44,*CYAN,a=185)
