"""Floor telegraphs and a fixed row showing the safe lane when it is off-screen."""

from math import sin

import pico2d

from effects import blended, glow, segment
from menu_ui import body_font
from power_backflow import WARNING_TIME, STRIKE_TIME
from window import SCREEN_WIDTH


SAFE = (228,244,230)
WARNING = (243,102,87)
LANES = ('왼쪽','중앙','오른쪽')


def draw_backflow(pattern, player, camera_x):
    if pattern is None:
        return
    progress = min(1,pattern.clock/WARNING_TIME)
    remaining = max(0,WARNING_TIME-pattern.clock)
    floor = pattern.floor
    with blended():
        pico2d.draw_rectangle(0,floor,959,539,7,10,22,a=126,filled=True)
        for i,(edge,next_edge) in enumerate(zip(pattern.edges,pattern.edges[1:])):
            left,right = max(0,edge-camera_x),min(SCREEN_WIDTH-1,next_edge-camera_x)
            if left>=right:
                continue
            mid = (left+right)/2
            if i==pattern.safe_lane:
                pico2d.draw_rectangle(left,floor,right,410,*SAFE,a=27,filled=True)
                glow(mid,floor+10,min(142,(right-left)/2),SAFE,alpha=125,squash=.26)
                segment((left,floor+5),(right,floor+5),SAFE,3)
                if right-left>=70:
                    label(mid-27,floor+17,'안전 구역',SAFE)
            else:
                flash = max(0,1-(pattern.clock-WARNING_TIME)/STRIKE_TIME)
                strength = 20+int(45*progress) if pattern.warning else 55+int(100*flash)
                pico2d.draw_rectangle(left,floor,right,465,*WARNING,a=strength,filled=True)
                segment((left,floor+5),(right,floor+5),WARNING,4)
                for k in range(int(left)+16,int(right)-12,48):
                    if pattern.warning:
                        segment((k,floor+8),(k+13,floor+23),WARNING,2)
                    else:
                        tip = k+4*sin(pattern.clock*40+k)
                        segment((k,floor+5),(tip,222),WARNING,3)
                        segment((tip,222),(k-7,451),(255,188,146),1)
    pico2d.draw_rectangle(282,304,698,365,10,18,28,filled=True)
    pico2d.draw_rectangle(282,304,698,365,115,135,145)
    timing = f'{remaining:.1f}초 후 방전' if pattern.warning else '방전 중'
    label(298,351,f'전력 역류 {pattern.step+1}/2   ·   {timing}',SAFE)
    current = pattern.lane_at(player.x)
    for i,name in enumerate(LANES):
        x = 297+i*131
        safe = i==pattern.safe_lane
        color = SAFE if safe else WARNING
        pico2d.draw_rectangle(x,313,x+121,338,*color)
        label(x+12,326,f'{name}  {"안전" if safe else "위험"}{"  ●" if i==current else ""}',color)


def label(x,y,text,color):
    body_font().draw(x,y,text,color)
