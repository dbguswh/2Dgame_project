"""기존 배선의 표시등과 모터·셔터 권취 동작을 연결한다."""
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
        segment(a,b,(23,34,40),5);segment(a,b,(119,112,87),1)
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
        from hospital_access_view import draw_shutter
        draw_shutter(stage,camera_x)
    for wx,wy in status_positions(stage):
        px=wx-camera_x
        if -8<px<width+8:
            pico2d.draw_rectangle(px-5,wy-5,px+5,wy+5,29,39,43,filled=True)
            pico2d.draw_circle(round(px),round(wy),2,96,91,66,filled=True)


def status_positions(stage):
    x,y=stage.ward.power_position
    return ((x,y+72),(stage.ward.gate.x-42,226),(stage.ward.gate.x,stage.ward.gate.feet_y+stage.ward.gate.height+4))


def draw_signals(stage,player,camera_x):
    ward=stage.ward
    if ward.activated:
        with blended():
            for index,(wx,wy) in enumerate(status_positions(stage)):
                if ward.power_elapsed<(index+1)*.05:continue
                color=LIVE if ward.gate.is_open else AMBER
                pico2d.draw_circle(round(wx-camera_x),round(wy),2,*color,filled=True)
                glow(wx-camera_x,wy,7,color,alpha=45)
    elif ward.guard_cleared and stage.circuit=='A':
        x,y=ward.power_position
        with blended():glow(x-camera_x,y+70,18,AMBER,alpha=60)
