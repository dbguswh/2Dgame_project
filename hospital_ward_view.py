"""아래 병동의 예비전원·실제 상층 셔터·층간 귀환 해치 표현."""
import pico2d
from effects import blended,glow,segment
import hospital_equipment as art

AMBER=(237,191,109)
LIVE=(126,215,194)
OFF=(77,105,112)


def wire_points(stage,camera_x):
    x,y=stage.ward.power_position;gx=stage.ward.gate.x
    return ((x-camera_x,y+72),(x-camera_x,226),(gx-42-camera_x,226),
            (gx-42-camera_x,398),(gx-camera_x,398))


def draw_ward(stage,camera_x,width=960):
    ward=stage.ward;x,y=ward.power_position;sx=x-camera_x
    points=wire_points(stage,camera_x)
    for a,b in zip(points,points[1:]):
        segment(a,b,(23,38,46),6);segment(a,b,(91,120,122),1)
    if -90<sx<width+90:
        art.draw_sprite('selector',sx,y,94,66)
        art.draw_sprite('manual_switch',sx-23,y+26,40,24)
        color=LIVE if ward.activated else AMBER if ward.guard_cleared else OFF
        pico2d.draw_rectangle(sx+13,y+51,sx+20,y+71,*color,filled=True)
        for yy in (y+15,y+24,y+33):
            pico2d.draw_line(sx+8,yy,sx+23,yy,143,174,173)
        # 배터리 팩과 다른 고정식 의료 예비전원 표식.
        from hospital_wayfinding import cross
        cross(sx,y+113,8,(134,172,170))
    if -70<ward.gate.x-camera_x<width+70:
        art.draw_door(ward.gate,camera_x,ward.activated)
        for dx in (-33,31):
            segment((ward.gate.x-camera_x+dx,196),(ward.gate.x-camera_x+dx,216),AMBER,2)
    draw_hatch(stage,camera_x)


def draw_hatch(stage,camera_x):
    ward=stage.ward;s=ward.hatch_solid
    a,b=s.left-camera_x,s.right-camera_x;y=s.top;mid=(a+b)/2
    if b<-24 or a>984:return
    progress=ward.hatch_progress
    # 패널은 실제 개구부 안으로 잘라 옆 상판 밑으로 수납된다.
    with blended((a,y-20,b,y)):
        for left,right in ((a,mid-(b-a)*.5*progress),(mid+(b-a)*.5*progress,b)):
            if right<=left:continue
            pico2d.draw_rectangle(left,y-19,right,y,48,66,73,filled=True)
            pico2d.draw_line(left,y,right,y,158,164,143)
            for wx in range(int(left)+4,int(right)-2,9):
                pico2d.draw_line(wx,y-16,wx+4,y-4,96,123,126)
            pico2d.draw_line(left,y-18,right,y-18,22,38,45)
    color=LIVE if ward.hatch_open else AMBER
    for x in (a,b):
        pico2d.draw_rectangle(x-4,y-25,x+4,y+3,37,54,63,filled=True)
        pico2d.draw_circle(round(x),round(y-6),2,166,170,145,filled=True)
        pico2d.draw_line(x-3,y+2,x+3,y+2,*color)


def draw_signals(stage,player,camera_x):
    ward=stage.ward;points=wire_points(stage,camera_x)
    if ward.activated:
        # 전원에서 셔터까지 흐르는 점등은 실제 셔터 진행률과 동기화한다.
        lengths=[abs(b[0]-a[0])+abs(b[1]-a[1]) for a,b in zip(points,points[1:])]
        remaining=sum(lengths)*min(1,ward.gate.progress*1.15)
        with blended():
            for a,b,length in zip(points,points[1:],lengths):
                ratio=min(1,max(0,remaining/max(1,length)))
                end=(a[0]+(b[0]-a[0])*ratio,a[1]+(b[1]-a[1])*ratio)
                if ratio>0:
                    pico2d.draw_line(*a,*end,*LIVE,a=165)
                    if ratio<1:glow(*end,14,LIVE,alpha=85)
                remaining-=length
    elif ward.guard_cleared and stage.circuit=='A':
        x,y=ward.power_position
        with blended():glow(x-camera_x,y+70,24,AMBER,alpha=85)
    if ward.hatch_open:
        x,y=ward.hatch_position;x-=camera_x
        with blended():
            for dy in (0,7):
                pico2d.draw_line(x-7,y+20+dy,x,y+13+dy,*LIVE,a=210)
                pico2d.draw_line(x,y+13+dy,x+7,y+20+dy,*LIVE,a=210)
            for side in (-44,44):glow(x+side,y,16,LIVE,alpha=45)
            glow(x,100,28,LIVE,alpha=35,squash=.25)
