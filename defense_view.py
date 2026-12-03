"""병원 제어실과 조명탑 방호 회로가 공유하는 표식과 전개 연출."""

from math import cos, pi, sin

import pico2d

from controls_view import fonts
from effects import blended, glow, polygon, segment
from guardian_wave import WAVE_FADE
from tower import DEFENSE_BLOCK_HEIGHT, DEFENSE_FLOOR, DEFENSE_HOLD, DEFENSE_RISE, DEFENSE_SOLID, DEFENSE_X

LIVE = (132, 232, 213)
OFFLINE = (115, 142, 149)
WARNING = (249, 194, 109)
EFFECT = f'지면 파동 {DEFENSE_HOLD:g}초 차단'
FIELD = (48, 196, 201)
HOT = (220, 255, 243)
WALL_HEIGHT = 182


def draw_mark(x, y, color=LIVE, scale=1):
    for dx, height in ((-5, 6), (0, 9), (5, 6)):
        pico2d.draw_rectangle(x+(dx-1)*scale,y-4*scale,x+(dx+1)*scale,y+(height-4)*scale,*color,filled=True)
    pico2d.draw_line(x-9*scale,y-6*scale,x+9*scale,y-6*scale,*color)


def ellipse(x, y, radius, rise, color, alpha):
    points = [(x+radius*cos(i*pi/12),y+rise*sin(i*pi/12)) for i in range(24)]
    for a, b in zip(points,points[1:]+points[:1]):
        pico2d.draw_line(*a,*b,*color,a=int(alpha))


def draw_surface(x, bottom, height, elapsed):
    top = bottom+height
    # The field is translucent so the boss and attack warnings remain visible through it.
    outline = ((x-23,bottom),(x+21,bottom),(x+37,bottom+height*.17),
               (x+24,top-height*.025),(x-16,top),(x-35,top-height*.19))
    glow(x,bottom+height*.46,74,FIELD,alpha=98,squash=1.25)
    polygon(outline,FIELD,53)
    polygon(((x-6,bottom),(x+10,bottom),(x+14,top-height*.025),(x-4,top-height*.02)),LIVE,55)
    with blended((x-34,bottom,x+34,top-1)):
        scan = bottom+height*(elapsed*1.7%1)
        for y in range(bottom+10,int(top)+9,19):
            for dx in (-17,11):
                px = x+dx
                yy = y+(8 if dx>0 else 0)
                cell = ((px-13,yy),(px-7,yy-8),(px+7,yy-8),
                        (px+13,yy),(px+7,yy+8),(px-7,yy+8))
                alpha = 65+int(127*max(0,1-abs(yy-scan)/41))
                for a,b in zip(cell,cell[1:]+cell[:1]):
                    pico2d.draw_line(*a,*b,*LIVE,a=alpha)
        glow(x,scan,40,HOT,alpha=85,squash=.21)
    for a,b in zip(outline,outline[1:]+outline[:1]):
        segment(a,b,FIELD,4)
        segment(a,b,LIVE,1.5)
    segment(outline[3],outline[4],HOT,3)
    for y in (bottom+height*.17,top-height*.19):
        glow(x,y,47,FIELD,alpha=68,squash=.24)


def draw_discharge(x, y, height, progress, direction, color, *, impact):
    strength=1-progress
    glow(x,y,72+32*progress,color,alpha=232*strength,squash=.55)
    ellipse(x,y,12+75*progress,4+17*progress,HOT,210*strength)
    for i in range(20):
        angle=i*2.39996
        reach=(17+(i%7)*8)*progress
        horizontal=direction*abs(cos(angle)) if impact else cos(angle)
        px=x+reach*horizontal
        py=y+(sin(angle)*.55+.4)*reach+height*progress*(i%4)/5
        tail=(px-horizontal*(3+i%5),py-3-i%6)
        polygon(((px-2,py),(px,py+3),(px+3,py),tail),color if i%3 else HOT,238*strength)
    if impact:
        # The incoming violet energy breaks away from the barrier instead of travelling through it.
        for i in range(8):
            px=x+direction*(11+progress*(15+i*5))
            py=y+(i-2)*5+progress*(8+i*3)
            pico2d.draw_line(px,py,px+direction*(5+i%4),py+2,214,153,255,a=int(238*strength))


def draw_barrier(stage, camera_x):
    progress = stage.defense_height/DEFENSE_BLOCK_HEIGHT
    if progress <= 0 or stage.guard_complete('core'):
        return
    x = DEFENSE_X-camera_x
    bottom = DEFENSE_FLOOR
    elapsed = stage.support_elapsed
    remaining = stage.defense_remaining
    height = WALL_HEIGHT*progress
    boss = stage.boss_actor
    with blended():
        glow(x,bottom+5,82,FIELD,alpha=180*progress,squash=.24)
        ellipse(x,bottom+6,39,9,LIVE,228*progress)
        ellipse(x,bottom+6,54,13,FIELD,174*progress)
        draw_surface(x,bottom,height,elapsed)
        if elapsed < .65:
            draw_discharge(x,bottom+9,height,elapsed/.65,1,LIVE,impact=False)
            glow(x,bottom+height,53,HOT,alpha=240*(1-elapsed/.65),squash=.35)
        for bolt in boss.bolts if boss is not None else ():
            if bolt.blocked_by is DEFENSE_SOLID and bolt.fade>0:
                draw_discharge(x-bolt.direction*15,bolt.y+16,height,
                               1-bolt.fade/WAVE_FADE,-bolt.direction,LIVE,impact=True)

    small, _ = fonts()
    label = (f'파동 차단 {remaining:.1f}초' if remaining else
             '방호벽 전개 중' if elapsed < DEFENSE_RISE else '방호벽 수납 중')
    y = bottom+WALL_HEIGHT+12
    label_width = small.measure(label)[0]
    width = max(138,label_width+22)
    label_x = max(width/2+8,x-32)
    accent = WARNING if 0 < remaining <= 2 else LIVE
    pico2d.draw_rectangle(label_x-width/2,y,label_x+width/2,y+27,12,32,39,filled=True)
    segment((label_x-width/2,y+27),(label_x+width/2,y+27),accent,2)
    small.draw(label_x-label_width/2,y+14,label,accent)
