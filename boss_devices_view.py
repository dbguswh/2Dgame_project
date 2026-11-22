"""전용 PNG와 실제 표적/낙하지점을 맞춘 핵실 전투 장치 표현."""
import pico2d
from math import sin,cos,pi
from effects import blended,glow,segment
from controls_view import fonts

CYAN=(132,227,237)
GOLD=(244,196,109)


def sprite(scene,name,x,y,opacity=1,zoom=1,angle=0):
    frame=scene.device_frames[name];l,t,r,b=frame['bounds'];ax,ay=frame['anchor'];scale=frame['scale']
    scale*=zoom
    image=scene.device_image;image.opacify(opacity)
    try:
        image.clip_composite_draw(l,1024-b,r-l,b-t,angle,'',x+(l+(r-l)/2-ax)*scale,
                                  y+(ay-t-(b-t)/2)*scale,(r-l)*scale,(b-t)*scale)
    finally:image.opacify(1)


def draw_devices(stage,camera_x):
    devices=stage.boss_devices;scene=stage.scene
    if scene is None:return
    x=devices.overload_position[0]-camera_x
    if -100<x<1060:
        sprite(scene,'overload_flash' if devices.overload_flash>0 else 'overload_used' if devices.overload_used else 'overload_ready',x,122,
               1 if devices.overload_flash>0 else .45 if devices.overload_used else .7 if not devices.available(stage) else 1)
        segment((x-30,129),(x-47,129),(105,133,141),3)
        segment((x-47,129),(x-47,225),(73,96,108),3)
    x=devices.latch_position[0]-camera_x
    if -100<x<1060:
        segment((x,317),(x,353),(102,118,128),3)
        segment((x-27,353),(x+27,353),(115,139,145),5)
        if devices.coil_state=='READY':sprite(scene,'coil_hanging',x,264,zoom=1.1)
        elif devices.coil_state in ('WARNING','FALLING'):
            sprite(scene,'coil_falling',x,devices.coil_y,zoom=1.1,angle=sin(devices.coil_elapsed*13)*.07)
            for dx in (-6,6):segment((x+dx,298),(x+dx/2,305),GOLD,2)
        else:sprite(scene,'coil_broken',x,96,.75)


def draw_signals(stage,camera_x):
    devices=stage.boss_devices;available=devices.available(stage)
    # 실물은 캐릭터 뒤에, 발광과 표식은 시야 마스크 위에 표시한다.
    small,_=fonts()
    pulse=.85+.15*sin(stage.visual_time*4)
    x,y=devices.overload_position;x-=camera_x
    if not devices.overload_used and available:
        with blended():
            glow(x,y,58,CYAN,alpha=140*pulse)
            glow(x,y,20,(220,255,255),alpha=130)
            pico2d.draw_circle(round(x),round(y),24,*CYAN,a=210)
            for dx in (-33,33):segment((x+dx,y-13),(x+dx,y+13),CYAN,2)
        if 35<x<925:
            small.draw(x-21,253,'과부하',CYAN)
            small.draw(x-25,234,'광륜·Q',(224,247,246))
    if devices.overload_flash>0:
        boss=stage.boss_actor
        if boss is not None:
            with blended():
                strength=devices.overload_flash/.6
                start=(x,y);end=(boss.x-camera_x,boss.feet_y+83)
                glow(*end,65,CYAN,alpha=210*strength)
                for i in range(10):
                    a=i/10;b=(i+1)/10
                    offset=(1 if i%2 else -1)*9*strength
                    first=(start[0]+(end[0]-start[0])*a,start[1]+(end[1]-start[1])*a)
                    last=(start[0]+(end[0]-start[0])*b,start[1]+(end[1]-start[1])*b+offset)
                    segment(first,last,CYAN,3*strength+1)
                    pico2d.draw_line(*first,*last,230,255,255,a=int(250*strength))
                    for branch in (-1,1):
                        pico2d.draw_line(*last,last[0]+8,last[1]+branch*13*strength,*CYAN,a=int(180*strength))
                glow(x,y,88,CYAN,alpha=220*strength)
    x,y=devices.latch_position;x-=camera_x
    if devices.coil_state=='READY' and available:
        with blended():
            glow(x,y,46,GOLD,alpha=145*pulse)
            for i in range(4):
                angle=stage.visual_time*.8+i*pi/2
                px=x+cos(angle)*23;py=y+sin(angle)*23
                segment((px,py),(px+cos(angle+.35)*6,py+sin(angle+.35)*6),GOLD,3)
            for a,b in (((x,y+13),(x+9,y)),((x+9,y),(x,y-13)),((x,y-13),(x-9,y)),((x-9,y),(x,y+13))):
                segment(a,b,GOLD,2)
            for dx in (-36,36):
                segment((x+dx,101),(x+dx,112),GOLD,2)
        if 45<x<915:
            small.draw(x-31,342,'낙하 코일',GOLD)
            small.draw(x+27,y+4,'↑ 광륜',(255,235,180))
    if devices.coil_state in ('WARNING','FALLING') or devices.impact_flash>0:
        with blended():
            if devices.coil_state!='SPENT':
                # 밝은 기둥은 낙하 위치만 표시하며 정확한 피해 폭은72px다.
                pico2d.draw_rectangle(x-36,101,x+36,300,*GOLD,a=24,filled=True)
                glow(x,devices.coil_y+20,53,GOLD,alpha=155)
                cut=min(1,devices.coil_elapsed/.35)
                for i in range(10):
                    angle=i*2.4
                    px=x+cos(angle)*cut*38;py=300+sin(angle)*cut*21-cut*cut*22
                    segment((px,py),(px+cos(angle)*6,py+sin(angle)*6),GOLD,2)
                if devices.coil_state=='FALLING':
                    for dx in (-30,-16,16,30):
                        segment((x+dx,devices.coil_y+34),(x+dx,devices.coil_y+91),GOLD,1.4)
            alpha=220 if devices.coil_state!='SPENT' else int(210*devices.impact_flash/.4)
            pico2d.draw_line(x-45,101,x+45,101,*GOLD,a=alpha)
            for dx in (-44,44):
                pico2d.draw_line(x+dx,101,x+dx,113,*GOLD,a=alpha)
            if devices.coil_state!='SPENT':
                for dx in range(-32,33,16):pico2d.draw_line(x+dx,103,x+dx+7,110,*GOLD,a=alpha)
            else:
                strength=devices.impact_flash/.4;progress=1-strength
                glow(x,116,122,GOLD,alpha=220*strength,squash=.65)
                glow(x,110,47,(255,249,211),alpha=225*strength)
                for i in range(32):
                    a=i*2*pi/32;b=(i+1)*2*pi/32;r=25+progress*115
                    pico2d.draw_line(x+cos(a)*r,105+sin(a)*r*.23,
                                      x+cos(b)*r,105+sin(b)*r*.23,*GOLD,a=int(240*strength))
                for i in range(19):
                    direction=-1 if i%2 else 1
                    px=x+direction*(8+progress*(20+i*4));py=108+sin(pi*progress)*(15+i%5*9)
                    segment((px,py),(px-direction*7,py+5),GOLD,2)


def camera_shake(stage):
    """명중 순간 카메라만 흔들고 이동/공격 판정 좌표는 유지한다."""
    devices=stage.boss_devices
    return sin(devices.impact_flash*95)*5*(devices.impact_flash/.4) if devices.impact_flash>0 else 0


def draw_device_status(stage,small):
    devices=stage.boss_devices
    over='사용 완료' if devices.overload_used else '광륜·Q' if devices.available(stage) else '방전 대기'
    coil={'READY':'↑ 조준 광륜' if devices.available(stage) else '준비 대기','WARNING':'낙하 준비','FALLING':'낙하 중','SPENT':'사용 완료'}[devices.coil_state]
    small.draw(280,376,f'과부하 {over}    코일 {coil}',(179,198,208))
