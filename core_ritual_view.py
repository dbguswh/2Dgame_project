"""광륜 봉인 절단과 랜턴의 빛으로 핵을 붕괴시키는 마지막 봉쇄."""
from math import sin,cos,pi
import pico2d
from effects import blended,glow,segment
from controls_view import fonts
from restoration_ending import CORE_POWER_LINK_AT

GOLD=(255,214,130)
CYAN=(156,241,234)
PURPLE=(184,104,239)


def draw_core_ritual(stage,player,camera_x):
    x=stage.core_position[0]-camera_x;y=184
    if not -140<x<1100:return
    state=stage.core_state;seal=stage.seal_elapsed
    collapse=max(0,min(1,(seal-CORE_POWER_LINK_AT)/.5)) if stage.sealed else 0
    size=84*(1-collapse)
    with blended():
        glow(x,y,62,PURPLE if not stage.sealed else CYAN,alpha=90*(1-collapse))
        if state=='PROTECTED':pico2d.draw_circle(round(x),y,66,*PURPLE,a=140)
    if stage.scene is not None and size>1:
        stage.scene.sprite('core',x,y-size/2,size,opacity=1-collapse)
    if state=='EXPOSED' or stage.core_cut and not stage.sealed:
        split=min(1,stage.core_cut_elapsed/.8) if stage.core_cut else 0
        with blended():
            for side in (-1,1):
                last=None
                for i in range(21):
                    a=(-pi/2+i*pi/20) if side>0 else (pi/2+i*pi/20)
                    point=(x+side*split*31+cos(a+side*split*.5)*45,y+sin(a+side*split*.5)*55)
                    if last:
                        segment(last,point,GOLD,3 if not split else 2)
                    last=point
            if not stage.core_cut:
                glow(x,y,82,GOLD,alpha=70+25*sin(stage.visual_time*4))
                for dx in (-56,56):segment((x+dx,y-10),(x+dx,y+10),GOLD,3)
            elif split<1:
                glow(x,y,85,(247,247,220),alpha=150*(1-split))
                for i in range(18):
                    a=i*2.4;r=12+split*100
                    px=x+cos(a)*r;py=y+sin(a)*r*.7
                    segment((px,py),(px+cos(a)*9,py+sin(a)*9),GOLD,2)
        small,_=fonts()
        small.draw(x-46,278,'봉인 해제' if stage.core_cut else '봉인 고리 · 광륜',CYAN if stage.core_cut else GOLD)
    if stage.sealed:
        # 전용 포즈의 랜턴 위치에서 실제 핵으로 연결한다. 얼굴 방향도 핵을 향한다.
        strength=min(1,max(0,(seal-.3)/.4))*(1-collapse)
        from context_motion_view import lantern_position
        lx,ly=lantern_position(player)
        origin=(lx-camera_x,ly)
        with blended():
            if strength>0:
                for dy in (-5,0,5):
                    segment((origin[0],origin[1]+dy),(x,y+dy*.2),CYAN,2+strength*2)
                segment(origin,(x,y),(243,255,247),2)
                glow(*origin,35,CYAN,alpha=190*strength)
                glow(x,y,105,CYAN,alpha=180*strength)
                for i in range(24):
                    a=i*2*pi/24+seal*3;r=74*(1-collapse)
                    px=x+cos(a)*r;py=y+sin(a)*r
                    pico2d.draw_line(px,py,px+cos(a)*13,py+sin(a)*13,*CYAN,a=int(200*strength))
            if collapse>0:
                pulse=sin(collapse*pi)
                glow(x,y,140,CYAN,alpha=240*pulse)
                pico2d.draw_circle(round(x),y,round(18+collapse*150),*CYAN,a=int(240*(1-collapse)))
