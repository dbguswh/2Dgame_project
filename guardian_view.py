"""핵실의 전용 바닥·봉쇄 셔터·핵 연결·수호자 예고와 체력 표시."""
from math import sin,cos,pi
import pico2d
from effects import blended,glow,segment
from controls_view import fonts

PURPLE=(182,103,233)
AMBER=(245,197,113)
OPEN=(134,220,210)


def draw_arena(stage,camera_x):
    scene=stage.scene
    if scene is None:return
    # 넓은 교전 바닥의 고압 설비는 뒷벽에 배치한다. 이동을 막는 엄폐물은 두지 않는다.
    for wx in (3212,3798):
        x=wx-camera_x
        if not -90<x<1050:continue
        scene.sprite('transformer',x,100,171,82,crop=.68,opacity=.7)
        for dx in (-31,31):segment((x+dx,104),(x+dx,278),(77,104,121),3)
    center=3504-camera_x
    for i in range(13):
        angle=pi*(i/12)
        x=center+cos(angle)*244
        y=99+sin(angle)*11
        pico2d.draw_line(x-9,y,x+9,y,123,112,143)
    for wx in range(3240,3809,64):
        x=wx-camera_x
        for dx in (0,8,16):pico2d.draw_line(x+dx,98,x+dx+4,103,150,125,87)
    gate=stage.arena_gate;x=gate.x-camera_x
    for dx in (-28,25):segment((x+dx,96),(x+dx,432),(82,101,117),5)
    if not gate.is_open:
        with blended((x-23,96,x+23,431)):
            bottom=96+gate.progress*344
            for yy in range(int(bottom),int(bottom+344),14):
                pico2d.draw_rectangle(x-22,yy,x+22,yy+11,49,63,80,filled=True)
                pico2d.draw_line(x-21,yy+11,x+21,yy+11,126,120,145)


def draw_arena_signals(stage,camera_x):
    from boss_devices_view import draw_signals
    draw_signals(stage,camera_x)
    boss=stage.boss_actor
    if boss is not None and boss.alive:
        # 핵에서 수호자의 실제 몸통으로 이어지는 연결은 장식 발광이며 전투 빛이 아니다.
        a=(stage.core_position[0]-camera_x,184);b=(boss.x-camera_x,boss.feet_y+85)
        with blended():
            last=a
            for i in range(1,14):
                t=i/13
                point=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t+sin(stage.visual_time*6+t*14)*5)
                pico2d.draw_line(*last,*point,*PURPLE,a=100 if not stage.boss_started else 185)
                last=point
            glow(*b,17,PURPLE,alpha=65)
    elif stage.guard_complete('core') and boss is not None and boss.state_time<.8:
        with blended():glow(stage.core_position[0]-camera_x,184,90,OPEN,alpha=155*(1-boss.state_time/.8))


def draw_guardian_signals(boss,camera_x):
    if not boss.alive or not boss.awake:return
    x,y=boss.x-camera_x,boss.feet_y
    with blended():
        if boss.state=='SLAM_WINDUP':
            progress=min(1,boss.state_time/(.65 if boss.phase==2 else .85))
            end=x+boss.face_dir*136
            pico2d.draw_line(x,y+3,end,y+3,*AMBER,a=145+int(progress*100))
            for i in range(4):
                px=x+boss.face_dir*(30+i*29)
                pico2d.draw_line(px,y+2,px+boss.face_dir*9,y+11,*AMBER,a=175)
            glow(x+boss.face_dir*70,y+6,50,AMBER,alpha=35+progress*50,squash=.22)
        elif boss.state=='WAVE_WINDUP':
            progress=min(1,boss.state_time/(.8 if boss.phase==2 else 1))
            glow(x+boss.face_dir*45,y+15,20+18*progress,PURPLE,alpha=100+100*progress)
            for i in range(1,8):
                px=x+boss.face_dir*i*40
                if 3200<=px+camera_x<=3808:pico2d.draw_line(px-8,y+5,px+8,y+5,*PURPLE,a=160)
            if boss.phase==2:
                for dx in (-8,8):pico2d.draw_circle(round(x+dx),round(y+144),3,*PURPLE,filled=True)
        elif boss.state=='BOSS_SLAM':
            glow(x+boss.face_dir*87,y+8,58,AMBER,alpha=140,squash=.35)
            for i in range(6):
                px=x+boss.face_dir*(28+i*18)
                pico2d.draw_line(px,y+3,px-boss.face_dir*9,y+20+i%3*8,255,214,146,a=200)
        if boss.phase==2:
            glow(x,y+83,18,PURPLE,alpha=100)
            for dx in (-1,1):segment((x+dx*3,y+65),(x+dx*15,y+92),PURPLE,2)
        if boss.armor_open_remaining>0 or boss.environment_open_remaining>0 or boss.state in ('RECOVER','PHASE_SHIFT'):
            pico2d.draw_line(x-21,y+130,x+21,y+130,*OPEN,a=200)
        if boss.environment_open_remaining>0:glow(x,y+83,25,OPEN,alpha=130)


def draw_boss_hud(stage,font):
    boss=stage.boss_actor
    if boss is None or not stage.boss_started or stage.guard_complete('core'):return
    small,_=fonts();left,right=280,700
    with blended():
        pico2d.draw_rectangle(left-16,364,right+16,425,8,15,25,a=220,filled=True)
    font.draw(left,415,'핵 수호자',(233,210,245))
    text=f'갑각 노출 {boss.environment_open_remaining:.1f}초' if boss.environment_open_remaining>0 else '갑각 균열' if boss.phase==2 else '핵과 연결'
    small.draw(right-142,415,text,OPEN if boss.environment_open_remaining>0 else (194,154,226))
    pico2d.draw_rectangle(left,394,right,402,44,32,55,filled=True)
    amount=(right-left)*max(0,boss.health)/boss.max_health
    if amount>0:pico2d.draw_rectangle(left,394,left+amount,402,175,100,215,filled=True)
    pico2d.draw_rectangle(left,394,right,402,137,106,154)
    from boss_devices_view import draw_device_status
    draw_device_status(stage,small)
