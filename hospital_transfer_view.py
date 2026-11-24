"""A 복구로 작동하는 의료 이송 승강대와 B 상층 연결 통로."""
import pico2d
from effects import blended,glow,segment
import hospital_equipment as art
from hospital_wayfinding import cross

LIVE=(132,216,208)
OFF=(84,108,117)
GOLD=(237,197,116)


def draw_transfer(stage,camera_x,width=960):
    lift=stage.lift;x=lift.x-camera_x
    live=stage.installed['A'];color=LIVE if live else OFF
    # 좁은 양측 레일과 의료 표식으로 변전소의 대형 화물 승강기와 구분한다.
    if -100<x<width+100:
        for dx in (-69,67):
            segment((x+dx,88),(x+dx,426),(31,49,60),8)
            segment((x+dx-1,88),(x+dx-1,426),(125,151,156),2)
        for dx in (-40,40):
            segment((x+dx,lift.y+18),(x+dx,418),(115,141,145),2)
        segment((x-75,420),(x+75,420),(70,98,110),8)
        cross(x,420,8,color)
        art.draw_sprite('trolley',x,lift.y-30,30,128)
        pico2d.draw_rectangle(x-64,lift.y-16,x+64,lift.y-4,44,67,79,filled=True)
        segment((x-64,lift.y-2),(x+64,lift.y-2),(177,193,181),4)
        for dx in (-57,57):
            segment((x+dx,lift.y+2),(x+dx,lift.y+32),color,3)
        if live:
            with blended():glow(x,lift.y-7,48,LIVE,alpha=35,squash=.17)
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
