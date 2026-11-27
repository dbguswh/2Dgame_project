"""변전소의 현재 목적지와 회로·핵 상태를 실제 장치 가까이에 표시한다."""
from math import sin
import pico2d
from controls_view import fonts
from effects import blended,glow,segment

GOLD=(242,204,128)
GREEN=(148,226,173)
PURPLE=(176,104,233)


def label(font,x,y,text,color=GOLD,width=150):
    with blended():
        pico2d.draw_rectangle(x-width/2,y-13,x+width/2,y+13,9,20,29,a=229,filled=True)
        pico2d.draw_line(x-width/2,y-13,x-width/2,y+13,*color,a=225)
    font.draw(x-width/2+9,y,text,color)


def draw_labels(stage,font,camera_x):
    if stage.sealed:return
    small,_=fonts()
    if stage.boss_started and not stage.guard_complete('core'):return
    for i,(wx,y) in enumerate(stage.breaker_positions):
        x=wx-camera_x
        if 80<x<880:label(small,x,y+137 if i==0 else y-31,f'{i+1}번 차단기 · '+('복구' if stage.breakers[i] else '배전실'),GREEN if stage.breakers[i] else GOLD,178)
    x=stage.charger_position[0]-camera_x
    if 70<x<890:label(small,x,212,'배터리 충전소' if stage.breakers[0] else '충전소 · 전원 대기',
                           (143,207,216) if stage.breakers[0] else GOLD,178)
    if hasattr(stage,'tower_lift_position'):
        gate=stage.core_gate
        gate_x=gate.x-camera_x
        if 24<gate_x<936:
            state='개방' if gate.is_open else '개방 중' if stage.both_breakers else '전원 대기'
            color=GREEN if gate.is_open else GOLD if stage.both_breakers else (235,155,126)
            sign_x=max(96,min(864,gate_x))
            label(small,sign_x,min(412,gate.feet_y+gate.height-42),f'고압 격벽 · {state}',color,172)
        x,y=stage.tower_lift_position
        if 50<x-camera_x<910:label(small,x-camera_x,y+166,'중앙 조명탑 승강기',GREEN if stage.both_breakers else GOLD,190)
        return
    x=stage.emergency_position[0]-camera_x
    if 80<x<880:
        label(small,x,235,'광륜용 비상전원 · '+('소진' if stage.emergency_used else '1회'),
              (139,157,164) if stage.emergency_used else (139,211,223),180)
    x=stage.core_position[0]-camera_x
    if 90<x<870:
        text={'PROTECTED':'그림자 핵 · 보호 중','EXPOSED':'광륜으로 봉인 고리 절단','WEAKENED':'봉인 해제 · 단말기 E','SEALED':'빛 주입 · 핵 붕괴'}[stage.core_state]
        label(small,x,315,text,GREEN if stage.sealed else GOLD,232)
    x=stage.seal_position[0]-camera_x
    if 60<x<920:label(small,min(884,x),214,'봉쇄 단말기',GREEN if stage.core_state=='WEAKENED' or stage.sealed else (161,148,172),122)


def draw_guidance(stage,player,camera_x):
    from guardian_view import draw_arena_signals
    draw_arena_signals(stage,camera_x)
    if stage.boss_started and not stage.guard_complete('core'):return
    if stage.lift.moving and stage.lift.rider is player:return
    small,_=fonts();wx,y,name=stage.navigation_target(player);x=wx-camera_x
    near=abs(wx-player.x)<=48 and abs(y-player.feet_y)<=8
    if not near and not stage.controls_locked:
        direction='←' if wx<player.x else '→'
        label(small,200,414,f'{direction} {name}',GOLD,352)
    if 16<x<944 and not stage.sealed:
        top=min(382,y+130+sin(stage.visual_time*4)*3)
        with blended():
            glow(x,top,12,GOLD,alpha=60)
            segment((x-7,top+4),(x,top-3),GOLD,2)
            segment((x,top-3),(x+7,top+4),GOLD,2)
    from core_ritual_view import draw_core_ritual
    draw_core_ritual(stage,player,camera_x)
    if stage.core_state=='WEAKENED':
        x=stage.seal_position[0]-camera_x
        with blended():glow(x,150,28,GREEN,alpha=80)
