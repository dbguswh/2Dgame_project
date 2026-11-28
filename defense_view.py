"""병원 제어실과 조명탑 방호 회로가 공유하는 표식과 전개 연출."""

import pico2d

from controls_view import fonts, keycap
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


def draw_station(scene, stage, camera_x):
    x,y = stage.support_position
    x -= camera_x
    wall_x = DEFENSE_X - camera_x
    color = LIVE if stage.support_enabled and (not stage.support_used or stage.defense_height) else OFFLINE
    scene.sprite('charger',x,y,75,49,opacity=.95 if stage.support_enabled else .6)
    segment((x,y+48),(x,y+79),(38,61,68),7)
    draw_mark(x,y+57,color)
    segment((x+17,y+6),(wall_x,y+6),(54,89,93),4)
    segment((x+17,y+7),(wall_x,y+7),color,1)
    pico2d.draw_rectangle(wall_x-20,y-3,wall_x+20,y+7,43,62,68,filled=True)
    for dx in (-15,-6,3,12):
        segment((wall_x+dx,y),(wall_x+dx+3,y+5),(192,157,102),2)


def draw_signals(stage, player, camera_x):
    if stage.guard_complete('core'):
        return
    small, keys = fonts()
    x, y = stage.support_position
    x -= camera_x
    wall_x = DEFENSE_X - camera_x
    height = stage.defense_height
    near = stage.near_support(player)
    boss = stage.boss_actor
    warning = boss is not None and boss.state == 'WAVE_WINDUP' and not stage.support_used
    color = WARNING if warning else LIVE
    if stage.support_enabled and not stage.support_used:
        show_key = near and stage.boss_active
        left = x - 152
        bottom = y + (170 if show_key else 196)
        pico2d.draw_rectangle(left,bottom,left+182,y+245,12,31,38,filled=True)
        pico2d.draw_rectangle(left,bottom,left+182,y+245,93,152,151)
        draw_mark(left+17,y+231,color)
        small.draw(left+32,y+231,'병원 제어실 연결',LIVE)
        state = '지면 파동 예고' if warning else EFFECT if stage.boss_active else '수호자 교전 대기'
        small.draw(left+14,y+208,state,color)
        if show_key:keycap('E','방호벽 전개',left+14,y+183,small,keys,width=23)
        with blended():
            glow(x,y+59,23,color,alpha=150 if warning else 65)
            glow(wall_x,y+8,34,color,alpha=120 if warning else 54,squash=.34)
    if height <= 0:
        if near and (stage.support_used or not stage.support_enabled):
            pico2d.draw_rectangle(x-34,y+117,x+148,y+145,14,28,38,filled=True)
            small.draw(x-20,y+131,'방호벽 사용 완료' if stage.support_used else '병원 제어실 미연결',OFFLINE)
        return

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
