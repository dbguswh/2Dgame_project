"""칼날 궤적과 같은 판정 영역에 남는 짧은 금빛 참격."""

from math import cos, sin, pi

import pico2d

from effects import blended, glow, polygon
from light_sword import SWORD_REACH, SPIN_REACH, sword_box, spin_box, dash_slash_box
from sword_motion import TAKEOFF, TURN, RETURN, ARRIVE


def stroke_state(player):
    if not player.is_attacking or player.attack_kind not in ('ground', 'air', 'upper'):
        return None
    air = player.attack_kind == 'air'
    rising = not air and player.attack_stage == 2
    start, end, linger = (.1, .22, .06) if air else (.12, .24, .10) if rising else (.1, .2, .08)
    elapsed = player.attack_elapsed
    if elapsed < start or elapsed >= end + linger:
        return None
    progress = min(1, (elapsed-start)/(end-start))
    opacity = max(0, 1-(max(0, elapsed-end)/linger))
    bounds = (player.get_attack_box() if player.attack_kind=='upper'
              else sword_box(player.x, player.feet_y, player.face_dir, air, player.solids, rising))
    return bounds, air, rising, progress, opacity


def draw_sword_stroke(player, camera_x=0):
    if player.finisher_motion is not None:
        draw_dash_stroke(player,camera_x)
        return
    if player.is_attacking and player.attack_kind=='ground' and player.attack_stage==3:
        elapsed=player.attack_elapsed
        if .20<=elapsed<.56:
            bounds=spin_box(player.x,player.feet_y,player.solids)
            if bounds:draw_spin_stroke(player,camera_x,bounds,min(1,(elapsed-.20)/.26),min(1,(.56-elapsed)/.10))
        return
    state = stroke_state(player)
    if state is None or state[0] is None:
        return
    bounds, air, rising, progress, opacity = state
    left, bottom, right, top = bounds
    x = player.x-camera_x+player.face_dir*12
    y = player.feet_y+(40 if air else 44 if rising else 45)
    angle = (-65*progress) if air else (-23+80*progress) if rising else (22-44*progress)
    angle_start, angle_end = (angle,angle+28) if air else (angle-25,angle) if rising else (angle,angle+22)
    minimum,maximum=(-65,0) if air else (-23,57) if rising else (-22,22)
    angle_start,angle_end=max(minimum,angle_start),min(maximum,angle_end)
    radius = SWORD_REACH
    if player.attack_kind=='upper':
        y=player.feet_y+44
        radius=112
        angle=20+75*progress
        angle_start,angle_end=angle-24,angle
    with blended((left-camera_x,bottom,right-camera_x,top)):
        for index in range(32):
            t0,t1=index/32,(index+1)/32
            a=(angle_start+(angle_end-angle_start)*t0)*pi/180
            b=(angle_start+(angle_end-angle_start)*t1)*pi/180
            taper=sin(pi*(t0+t1)/2)**.65
            for width,alpha,color in ((14,82,(244,175,65)),(7,160,(255,215,133)),(2,230,(255,246,208))):
                outer=radius
                inner_a=radius-width*sin(pi*t0)**.65
                inner_b=radius-width*sin(pi*t1)**.65
                pts=((x+player.face_dir*cos(a)*inner_a,y+sin(a)*inner_a),
                     (x+player.face_dir*cos(a)*outer,y+sin(a)*outer),
                     (x+player.face_dir*cos(b)*outer,y+sin(b)*outer),
                     (x+player.face_dir*cos(b)*inner_b,y+sin(b)*inner_b))
                polygon(pts,color,alpha*opacity*(.3+.7*taper))
        tip=angle*pi/180
        glow(x+player.face_dir*cos(tip)*(radius-4),y+sin(tip)*(radius-4),
             13 if rising else 10,(255,222,148),alpha=140*opacity)


def draw_spin_stroke(player,camera_x,bounds,progress,opacity):
    left,bottom,right,top=bounds
    x,y=player.x-camera_x,player.feet_y+48
    angle=pi+2*pi*progress
    # 낮고 넓은 궤적이 허리 주위를 한 바퀴 돌고 바로 사라진다.
    with blended((left-camera_x,bottom,right-camera_x,top)):
        for i in range(40):
            t0,t1=i/40,(i+1)/40
            a=angle-(1-t0)*pi*.85;b=angle-(1-t1)*pi*.85
            for width,alpha,color in ((12,75,(234,150,53)),(6,160,(255,212,118)),(2,225,(255,247,209))):
                r=SPIN_REACH
                taper=sin(pi*(t0+t1)/2)**.6
                points=((x+player.face_dir*cos(a)*(r-width*taper),y+sin(a)*(r-width*taper)*.42),
                        (x+player.face_dir*cos(a)*r,y+sin(a)*r*.42),
                        (x+player.face_dir*cos(b)*r,y+sin(b)*r*.42),
                        (x+player.face_dir*cos(b)*(r-width*taper),y+sin(b)*(r-width*taper)*.42))
                polygon(points,color,alpha*opacity*(.2+.8*taper))
        glow(x+player.face_dir*cos(angle)*SPIN_REACH,y+sin(angle)*SPIN_REACH*.42,
             14,(255,222,155),alpha=135*opacity)


def draw_dash_echoes(player,image,draw_args):
    move=player.finisher_motion
    if TURN <= player.attack_elapsed < RETURN:return
    distance=abs(player.x-move.trail_origin)
    strength=max(0.,min(1.,(ARRIVE-player.attack_elapsed)/.065))
    try:
        for length,opacity in ((61,.10),(41,.17),(21,.27)):
            if length<distance:
                image.opacify(opacity*strength)
                x=draw_args[6]-move.strike_direction*length
                image.clip_composite_draw(*draw_args[:6],x,*draw_args[7:])
    finally:
        image.opacify(1.)


def draw_dash_stroke(player,camera_x):
    move=player.finisher_motion
    elapsed=player.attack_elapsed
    if move.travel is None:return
    if move.travel and TURN<=elapsed<RETURN:
        pulse=sin(pi*(elapsed-TURN)/(RETURN-TURN))
        x=player.x-camera_x
        y=player.feet_y+48
        with blended():
            glow(x,y,9+9*pulse,(255,206,128),alpha=140*pulse)
            polygon(((x-12,y),(x,y+7*pulse),(x+12,y),(x,y-7*pulse)),(255,234,179),180*pulse)
    if move.travel:
        start,end=(RETURN,ARRIVE) if move.returning else (TAKEOFF,TURN)
    else:
        start,end=.20,.34
    if not start<=elapsed<end+.06:return
    opacity=min(1.,(elapsed-start)/.05,(end+.06-elapsed)/.08)
    bounds=dash_slash_box(player.x,move,player.solids)
    if bounds is None:return
    left,bottom,right,top=bounds
    face=move.strike_direction
    x=player.x-camera_x
    y=min(top-4,player.feet_y+(58 if move.returning else 44))
    tip=(right if face>0 else left)-camera_x
    if move.travel:
        tail=x-face*min(93,abs(player.x-move.trail_origin))
    else:
        tail=x
    # 뒤로 갈수록 가늘어지는 칼빛. 실제로 밟은 길에만 흔적을 남긴다.
    with blended((min(tail,left-camera_x),bottom,max(tail,right-camera_x),top)):
        rise=17 if move.returning else -12
        for width,color,alpha in ((14,(171,103,40),110),(7,(255,194,79),218),(2,(255,246,205),255)):
            middle=x+(tip-x)*.44
            polygon(((tail,y-rise),(middle,y-rise*.22+width),(tip,y+rise*.4),
                     (middle,y-rise*.22-width*.45)),color,alpha*opacity)
        glow(tip,y+rise*.4,14,(255,214,125),alpha=170*opacity)
        for index in range(7):
            offset=face*index*9
            px=tip-offset
            py=y+((index*13)%29)-14
            pico2d.draw_line(px,py,px-face*(7+index*2),py-2,255,196,100,a=int(160*opacity))
