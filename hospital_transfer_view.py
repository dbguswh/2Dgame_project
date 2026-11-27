"""A 복구로 작동하는 의료 이송 승강대와 B 상층 연결 통로."""
import pico2d
from controls_view import fonts, keycap
from effects import blended,glow,segment
import hospital_equipment as art
from hospital_wayfinding import cross

LIVE=(132,216,208)
OFF=(84,108,117)
GOLD=(237,197,116)


def draw_transfer_prompt(x, y, label):
    # 위층에서는 탑승 안내를 차 옆에 두어 머리 위 명패와 겹치지 않게 한다.
    left = max(12, min(768, x - (241 if y > 96 else 87)))
    center = 378 if y > 96 else 238
    pico2d.draw_rectangle(left,center-15,left+178,center+15,15,32,39,filled=True)
    pico2d.draw_rectangle(left,center-15,left+178,center+15,108,148,148)
    small, keys = fonts()
    if label.startswith('E: '):
        keycap('E',label[3:],left+9,center,small,keys,width=23)
    else:
        small.draw(left+10,center,label,(188,213,209))


def draw_car(x, y, color):
    # 유리 뒤판과 외곽 프레임을 쓰고, 발판 위는 캐릭터가 보이도록 비워 둔다.
    with blended():
        pico2d.draw_rectangle(x-53,y+7,x+53,y+103,62,112,120,a=55,filled=True)
        segment((x-40,y+21),(x-12,y+96),(92,141,145),2)
        segment((x-32,y+32),(x-8,y+96),(92,141,145),1)
    for dx in (-59,59):
        segment((x+dx,y),(x+dx,y+110),(28,49,57),9)
        segment((x+dx-2,y+3),(x+dx-2,y+111),(127,154,152),2)
        segment((x+dx,y+24),(x+dx,y+64),color,3)
    pico2d.draw_rectangle(x-64,y-16,x+64,y,35,56,66,filled=True)
    pico2d.draw_rectangle(x-64,y-16,x+64,y+1,139,166,159)
    segment((x-62,y-1),(x+62,y-1),color,3)
    for dx in range(-56,57,14):
        segment((x+dx,y-12),(x+dx+5,y-7),(203,174,108),2)
    pico2d.draw_rectangle(x-64,y+101,x+64,y+118,28,50,57,filled=True)
    segment((x-65,y+118),(x+65,y+118),(132,158,152),2)
    segment((x-55,y+102),(x+55,y+102),color,3)
    cross(x,y+110,5,color)
    with blended():
        glow(x,y+98,48,color,alpha=47,squash=.33)
        glow(x,y+3,58,color,alpha=47,squash=.18)


def draw_transfer(stage,camera_x,width=960):
    lift=stage.lift;x=lift.x-camera_x
    live=stage.installed['A'];color=LIVE if live else OFF
    if -100<x<width+100:
        with blended():
            pico2d.draw_rectangle(x-67,96,x+67,421,16,36,43,a=153,filled=True)
        for dx in (-70,70):
            segment((x+dx,88),(x+dx,426),(40,64,75),13)
            segment((x+dx-3,88),(x+dx-3,426),(121,150,153),2)
            for yy in range(112,408,48):
                segment((x+dx-6,yy),(x+dx+6,yy),(96,114,110),2)
        for dx in (-38,38):
            segment((x+dx,lift.y+117),(x+dx,417),(133,148,140),2)
        pico2d.draw_rectangle(x-80,407,x+80,435,23,41,50,filled=True)
        pico2d.draw_rectangle(x-80,407,x+80,435,129,153,144)
        cross(x-65,421,5,color)
        small,_=fonts()
        small.draw(x-52,421,'환자 이송 승강대',(216,235,225) if live else (158,184,184))
        stage_lamp = GOLD if lift.moving else color
        with blended():
            glow(x+65,421,15,stage_lamp,alpha=64)
            pico2d.draw_circle(x+65,421,3,*stage_lamp,filled=True)
        draw_car(x,lift.y,stage_lamp)
    for wx,wy in stage.call_positions:
        sx=wx-camera_x
        if not -30<sx<width+30:continue
        art.draw_sprite('manual_switch',sx,wy+16,44,27)
        pico2d.draw_circle(round(sx),round(wy+43),3,*color,filled=True)
    if -70<stage.transfer_gate.x-camera_x<width+70:
        art.draw_door(stage.transfer_gate,camera_x,live)
    # 첫 복구 장치에서 이송 승강대까지 실제 동력 연결을 보여 준다.
    a=stage.fixture_position[0]-camera_x;b=lift.x-camera_x
    segment((a,244),(b-76,244),(26,44,52),7)
    segment((b-76,244),(b-76,420),(26,44,52),7)
    segment((a,244),(b-76,244),color,2)
    segment((b-76,244),(b-76,420),color,2)
    for wx in range(1888,2432,64):
        sx=wx-camera_x
        if not -20<sx<width+20:continue
        segment((sx,282),(sx+22,282),GOLD if live and not stage.parts['B'] else color,2)
