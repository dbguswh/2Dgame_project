"""병원 제어실과 조명탑 방호 회로가 공유하는 표식과 전개 연출."""

import pico2d

from controls_view import fonts
from effects import blended, glow, segment
from tower import DEFENSE_FLOOR, DEFENSE_HOLD, DEFENSE_RISE, DEFENSE_X

LIVE = (132, 232, 213)
OFFLINE = (115, 142, 149)
WARNING = (249, 194, 109)
EFFECT = f'지면 파동 {DEFENSE_HOLD:g}초 차단'


def draw_mark(x, y, color=LIVE, scale=1):
    for dx, height in ((-5, 6), (0, 9), (5, 6)):
        pico2d.draw_rectangle(x+(dx-1)*scale,y-4*scale,x+(dx+1)*scale,y+(height-4)*scale,*color,filled=True)
    pico2d.draw_line(x-9*scale,y-6*scale,x+9*scale,y-6*scale,*color)


def draw_barrier(stage, camera_x):
    height = stage.defense_height
    if height <= 0 or stage.guard_complete('core'):
        return
    small, _ = fonts()
    wall_x = DEFENSE_X - camera_x
    bottom = DEFENSE_FLOOR
    top = bottom + height
    with blended():
        pico2d.draw_rectangle(wall_x-9,bottom,wall_x+9,top,42,116,119,a=205,filled=True)
        glow(wall_x,bottom+height/2,43,LIVE,alpha=111,squash=.8)
        glow(wall_x,top,24,LIVE,alpha=128,squash=.5)
    for dx in (-9,9):
        segment((wall_x+dx,bottom),(wall_x+dx,top),LIVE,2)
    segment((wall_x-9,top),(wall_x+9,top),(224,255,238),3)
    for level in range(12,int(height),13):
        segment((wall_x-7,bottom+level),(wall_x+7,bottom+level),(101,197,183),1)
    remaining = stage.defense_remaining
    label = (f'파동 차단 {remaining:.1f}초' if remaining else
             '방호벽 전개 중' if stage.support_elapsed < DEFENSE_RISE else '방호벽 수납 중')
    pico2d.draw_rectangle(wall_x-71,top+9,wall_x+71,top+34,12,32,39,filled=True)
    small.draw(wall_x-62,top+22,label,LIVE)
