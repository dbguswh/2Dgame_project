"""전용 PNG와 실제 표적/낙하지점을 맞춘 핵실 전투 장치 표현."""
import pico2d
from effects import blended,glow,segment
from controls_view import fonts

CYAN=(132,227,237)
GOLD=(244,196,109)


def sprite(scene,name,x,y,opacity=1):
    frame=scene.device_frames[name];l,t,r,b=frame['bounds'];ax,ay=frame['anchor'];scale=frame['scale']
    image=scene.device_image;image.opacify(opacity)
    try:
        image.clip_draw(l,1024-b,r-l,b-t,x+(l+(r-l)/2-ax)*scale,
                        y+(ay-t-(b-t)/2)*scale,(r-l)*scale,(b-t)*scale)
    finally:image.opacify(1)


def draw_devices(stage,camera_x):
    devices=stage.boss_devices;scene=stage.scene
    if scene is None:return
    x=devices.overload_position[0]-camera_x
    if -100<x<1060:
        sprite(scene,'overload_flash' if devices.overload_flash>0 else 'overload_used' if devices.overload_used else 'overload_ready',x,122,
               1 if devices.overload_flash>0 else .55 if devices.overload_used or not devices.available(stage) else 1)
        segment((x-30,129),(x-47,129),(105,133,141),3)
        segment((x-47,129),(x-47,225),(73,96,108),3)
    x=devices.latch_position[0]-camera_x
    if -100<x<1060:
        segment((x,317),(x,353),(102,118,128),3)
        segment((x-27,353),(x+27,353),(115,139,145),5)
        if devices.coil_state=='READY':sprite(scene,'coil_hanging',x,264)
        elif devices.coil_state in ('WARNING','FALLING'):
            sprite(scene,'coil_falling',x,devices.coil_y)
            for dx in (-6,6):segment((x+dx,298),(x+dx/2,305),GOLD,2)
        else:sprite(scene,'coil_broken',x,96,.75)


def draw_signals(stage,camera_x):
    devices=stage.boss_devices;available=devices.available(stage)
    small,_=fonts()
    x,y=devices.overload_position;x-=camera_x
    if not devices.overload_used and available:
        with blended():
            glow(x,y,25,CYAN,alpha=85)
            pico2d.draw_circle(round(x),round(y),18,*CYAN,a=150)
        if 16<x<944:small.draw(x-25,233,'광륜·Q',CYAN)
    if devices.overload_flash>0:
        boss=stage.boss_actor
        if boss is not None:
            with blended():
                strength=devices.overload_flash/.6
                start=(x,y);end=(boss.x-camera_x,boss.feet_y+83)
                for i in range(10):
                    a=i/10;b=(i+1)/10
                    offset=(1 if i%2 else -1)*9*strength
                    pico2d.draw_line(start[0]+(end[0]-start[0])*a,start[1]+(end[1]-start[1])*a,
                                      start[0]+(end[0]-start[0])*b,start[1]+(end[1]-start[1])*b+offset,
                                      *CYAN,a=int(235*strength))
                glow(x,y,42,CYAN,alpha=180*strength)
    x,y=devices.latch_position;x-=camera_x
    if devices.coil_state=='READY' and available:
        with blended():
            for a,b in (((x,y+13),(x+9,y)),((x+9,y),(x,y-13)),((x,y-13),(x-9,y)),((x-9,y),(x,y+13))):
                segment(a,b,GOLD,2)
        if 24<x<936:small.draw(x+16,y+17,'↑ 광륜',GOLD)
    if devices.coil_state in ('WARNING','FALLING') or devices.impact_flash>0:
        with blended():
            alpha=220 if devices.coil_state!='SPENT' else int(210*devices.impact_flash/.4)
            pico2d.draw_line(x-45,101,x+45,101,*GOLD,a=alpha)
            for dx in (-44,44):
                pico2d.draw_line(x+dx,101,x+dx,113,*GOLD,a=alpha)
            if devices.coil_state!='SPENT':
                for dx in range(-32,33,16):pico2d.draw_line(x+dx,103,x+dx+7,110,*GOLD,a=alpha)
            else:glow(x,113,65,GOLD,alpha=170*devices.impact_flash/.4,squash=.45)


def draw_device_status(stage,small):
    devices=stage.boss_devices
    over='사용 완료' if devices.overload_used else '광륜·Q' if devices.available(stage) else '방전 대기'
    coil={'READY':'↑ 조준 광륜' if devices.available(stage) else '준비 대기','WARNING':'낙하 준비','FALLING':'낙하 중','SPENT':'사용 완료'}[devices.coil_state]
    small.draw(280,376,f'과부하 {over}    코일 {coil}',(179,198,208))
