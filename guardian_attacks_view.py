"""핵 수호자의 실제 공격 상자와 상태 시간에 맞춘 명확한 전투 효과."""
from math import sin,cos,pi
import pico2d
from effects import blended,glow,polygon,segment

GOLD=(255,185,70)
HOT=(255,245,195)
VIOLET=(197,109,255)
CYAN=(132,238,223)


def ellipse(x,y,rx,ry,color,alpha=200,width=1):
    for i in range(28):
        a=i*2*pi/28;b=(i+1)*2*pi/28
        segment((x+cos(a)*rx,y+sin(a)*ry),(x+cos(b)*rx,y+sin(b)*ry),color,width)


def draw_attacks(boss,camera_x):
    x,y=boss.x-camera_x,boss.feet_y
    with blended():
        if boss.state in ('SLAM_WINDUP','BOSS_SLAM'):
            box=boss.slam_box()
            if box is None:return
            left,right=box[0]-camera_x,box[2]-camera_x
            if right>left:
                center=(left+right)/2
                if boss.state=='SLAM_WINDUP':
                    progress=min(1,boss.state_time/(.65 if boss.phase==2 else .85))
                    pico2d.draw_rectangle(left,y+1,right,y+12,*GOLD,a=35+int(progress*60),filled=True)
                    # 상자 양끝과 위쪽 세로 표식은 점프가 아닌 범위 밖 회피임을 보여 준다.
                    for edge in (left,right):
                        segment((edge,y+2),(edge,y+28),GOLD,2)
                    segment((left,y+2),(left+(right-left)*progress,y+2),HOT,3)
                    for i in range(5):
                        sx=left+(right-left)*(i+.5)/5
                        segment((sx-4,y+7),(sx+4,y+16),GOLD,1)
                    handx=x+boss.face_dir*30
                    glow(handx,y+119,22+12*progress,GOLD,alpha=95+105*progress)
                    for i in range(6):
                        a=i*pi/3+boss.state_time*3;r=32-19*progress
                        segment((handx+cos(a)*r,y+119+sin(a)*r),
                                (handx+cos(a)*(r+6),y+119+sin(a)*(r+6)),HOT,2)
                else:
                    t=min(1,boss.state_time/.24);strength=1-t
                    # 짧고 큰 팔 궤적. 밑변은 실제 타격 구간 안에 맞춘다.
                    hitx=x+boss.face_dir*86
                    points=[]
                    for i in range(13):
                        q=i/12
                        points.append((x+boss.face_dir*(20+84*q),y+126*(1-q*q)+8))
                    for a,b in zip(points,points[1:]):
                        segment(a,b,GOLD,10*strength+2)
                        segment(a,b,HOT,3*strength+1)
                    pico2d.draw_rectangle(left,y+1,right,y+8,*HOT,a=int(200*strength),filled=True)
                    glow(hitx,y+15,68,GOLD,alpha=195*strength,squash=.6)
                    for i in range(14):
                        direction=1 if i%2 else -1
                        px=max(left,min(right,hitx+direction*(5+t*(15+i*3))))
                        py=y+5+sin(pi*t)*(10+i%4*12)
                        segment((px,py),(px-direction*6,py+6),HOT if i%3==0 else GOLD,2)
                    # 타격의 높이는90px다. 지면 파동과 혼동할 큰 바닥 원은 만들지 않는다.
                    if t<.32:
                        segment((hitx,y+9),(hitx,y+83),HOT,3)
        elif boss.state=='WAVE_WINDUP':
            progress=min(1,boss.state_time/(.8 if boss.phase==2 else 1))
            hx=x+boss.face_dir*45
            glow(hx,y+16,27+18*progress,VIOLET,alpha=140+90*progress,squash=.7)
            ellipse(hx,y+15,26-12*progress,12,VIOLET,width=2)
            for i in range(3):
                sx=hx+boss.face_dir*(40+i*42)
                pico2d.draw_line(sx-8,y+3,sx+8,y+3,*VIOLET,a=100+int(progress*100))
            if boss.phase==2:
                for dx in (-6,6):pico2d.draw_circle(round(hx+dx),round(y+38),3,*HOT,filled=True)
        elif boss.state=='WAVE_RELEASE':
            t=min(1,boss.state_time/.5)
            glow(x+boss.face_dir*43,y+12,49,VIOLET,alpha=170*(1-t),squash=.35)
        elif boss.state=='PHASE_SHIFT':
            progress=min(1,boss.state_time/.75)
            glow(x,y+83,65,VIOLET,alpha=150*sin(pi*progress))
            for i in range(12):
                a=i*pi/6+progress
                r=20+progress*45
                segment((x+cos(a)*r*.7,y+82+sin(a)*r),
                        (x+cos(a)*(r+7)*.7,y+82+sin(a)*(r+7)),VIOLET,2)
        if boss.state in ('RECOVER','DEVICE_STUN') or boss.armor_open_remaining>0:
            glow(x,y+83,23,CYAN,alpha=135)
            for direction in (-1,1):
                segment((x,y+66),(x+direction*13,y+79),CYAN,3)
                segment((x+direction*13,y+79),(x+direction*7,y+98),CYAN,2)


def camera_shake(stage):
    boss=stage.boss_actor
    if boss is None or not boss.alive:return 0
    if boss.state=='BOSS_SLAM' and boss.state_time<.24:
        return sin(boss.state_time*95)*3*(1-boss.state_time/.24)
    if boss.state=='PHASE_SHIFT':
        return sin(boss.state_time*65)*1.5*sin(pi*min(1,boss.state_time/.75))
    return 0
