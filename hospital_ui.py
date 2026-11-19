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
    if stage.in_hub and stage.record_time<=0:
        x=1472-camera_x-204
        with blended():
            pico2d.draw_rectangle(x,319,x+408,399,9,21,29,a=232,filled=True)
            pico2d.draw_line(x,399,x+408,399,108,147,148)
        small.draw(x+14,381,'운하 병원  /  부품을 하나씩 중앙에 설치',GOLD)
        for key,y in (('A',355),('B',331)):
            color=GREEN if stage.installed[key] else GOLD if stage.circuit==key else (166,184,192)
            small.draw(x+14,y,f'{"←" if key=="A" else "→"} {key} {NAMES[key]}',color)
            small.draw(x+165,y,circuit_status(stage,key),color)
    x=stage.exit_position[0]-camera_x
    if 100<x<860:
        plate(small,x-91,294,'변전소 연결 통로',GREEN if stage.fixture_powered else (149,164,171),182)
        if not stage.fixture_powered:small.draw(x-68,271,'두 구역 복구 후 개방',(143,158,169))
    fx=stage.fixture_position[0]-camera_x
    if not stage.fixture_powered and 80<fx<880:
        plate(small,fx-69,236,'중앙 복구 장치',GOLD if stage.carried_key else (160,184,189),138)
    for key,(wx,y) in stage.part_positions.items():
        x=wx-camera_x
        if not stage.parts[key] and 18<x<942:
            name='A 전력 퓨즈' if key=='A' else 'B 전원 모듈'
            small.draw(max(24,min(810,x-52)),y+79,name,GOLD)
    if stage.record_time>0:
        plate(small,24,363,'시설 기록: 정전의 원인은 그림자 핵이다.',(201,208,198),410)


def draw_guidance(stage,player,camera_x):
    small,_=fonts()
    wx,y,name=stage.navigation_target(player)
    x=wx-camera_x
    near=abs(wx-player.x)<=48 and abs(y-player.feet_y)<=8
    direction='E' if near else '←' if wx<player.x-32 else '→' if wx>player.x+32 else '↓' if y<player.feet_y-16 else '↑'
    if not near and not stage.in_hub and not stage.fixture_powered:
        plate(small,24,414,f'{direction}  {name}',GOLD,334)
    color=GREEN if stage.fixture_powered else GOLD
    if 16<x<944:
        top=min(380,y+49+sin(stage.visual_time*4)*3)
        with blended():
            glow(x,top-7,15,color,alpha=65,squash=.7)
            for dy in (0,6):
                segment((x-7,top+dy),(x,top-6+dy),color,2)
                segment((x,top-6+dy),(x+7,top+dy),color,2)
    target=stage.exit_position if stage.fixture_powered else stage.fixture_position if stage.carried_key else stage.part_positions[stage.circuit]
    sx=target[0]-camera_x;sy=target[1]
    if -50<sx<1010:
        with blended():glow(sx,sy+31,34,color,alpha=63+sin(stage.visual_time*3)*15,squash=1.3)
    for box in stage.supply_boxes:
        bx=box.x-camera_x
        if not box.opened and 16<bx<944:
            with blended():
                glow(bx,box.feet_y+22,19,CYAN,alpha=35)
                pico2d.draw_line(bx-8,box.feet_y+44,bx+8,box.feet_y+44,*CYAN,a=185)
