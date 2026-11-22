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
    small,_=fonts()
    if stage.boss_started and not stage.guard_complete('core'):return
    for i,(wx,y) in enumerate(stage.breaker_positions):
        x=wx-camera_x
        if 80<x<880:label(small,x,y+137 if i==0 else y-31,f'{i+1}번 차단기 · '+('복구' if stage.breakers[i] else '배전실'),GREEN if stage.breakers[i] else GOLD,178)
    x=stage.charger_position[0]-camera_x
    if 70<x<890:label(small,x,212,'비상 배터리 충전',(143,207,216),154)
    x=stage.emergency_position[0]-camera_x
    if 80<x<880:
        label(small,x,235,'핵실 비상전원 · '+('소진' if stage.emergency_used else '1회'),
              (139,157,164) if stage.emergency_used else (139,211,223),180)
    x=stage.core_position[0]-camera_x
    if 90<x<870:
        text={'PROTECTED':'그림자 핵 · 보호 중','EXPOSED':f'핵 약화 {stage.core_hits}/2 · 섬광 공격','WEAKENED':'핵 약화 완료','SEALED':'그림자 핵 봉쇄 완료'}[stage.core_state]
        label(small,x,315,text,GREEN if stage.sealed else GOLD,232)
    x=stage.seal_position[0]-camera_x
    if 60<x<920:label(small,min(884,x),214,'봉쇄 단말기',GREEN if stage.core_state=='WEAKENED' or stage.sealed else (161,148,172),122)


def draw_guidance(stage,player,camera_x):
    from guardian_view import draw_arena_signals
    draw_arena_signals(stage,camera_x)
    if stage.boss_started and not stage.guard_complete('core'):return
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
    x=stage.core_position[0]-camera_x
    if -130<x<1090:
        state=stage.core_state
        color=GREEN if stage.sealed else PURPLE
        with blended():
            glow(x,184,64,color,alpha=35 if stage.sealed else 55 if state=='WEAKENED' else 100)
            if state=='PROTECTED':
                pico2d.draw_circle(x,184,66,*PURPLE,a=140)
                for dx in (-49,49):segment((x+dx,136),(x+dx,232),PURPLE,2)
            if stage.core_flash>0:glow(x,184,79,(245,237,197),alpha=230*stage.core_flash/.28)
        # 핵 자체의 발광은 시야 마스크 위에 그린다. 전투 조명 판정은 만들지 않는다.
        if stage.scene is not None:
            stage.scene.sprite('core',x,142,84,opacity=.18 if stage.sealed else .7 if state=='WEAKENED' else 1)
        if state in ('EXPOSED','WEAKENED'):
            pico2d.draw_rectangle(x-35,283,x+35,288,32,36,50,filled=True)
            end=x-35+70*(2-stage.core_hits)/2
            if end>x-35:pico2d.draw_rectangle(x-35,283,end,288,174,111,216,filled=True)
    if stage.core_state=='WEAKENED':
        x=stage.seal_position[0]-camera_x
        with blended():glow(x,150,28,GREEN,alpha=80)
