"""기존 Warden 몸동작과 손 위치를 이용한 무기 수납·장착 표현."""

from math import cos, pi, sin

import pico2d

from carbine_view import draw_at_grip
from context_motion_view import stance_frame
from effects import blended, glow, polygon, segment
from enemy_art import draw_halo
from weapon_swap import NAMES


COLORS = {'sword': (247,209,126), 'ring': (139,223,218), 'carbine': (222,172,243)}


def smooth(t):
    t = max(0.,min(1.,t))
    return t*t*(3-2*t)


def draw_pose(data, image, frame, x, y, direction, angle):
    left,bottom,width,height = frame['rect']
    feet_x,feet_y = frame['feet']
    scale = 96/data['reference_height']
    dx,dy = (width/2-feet_x)*scale*direction,(height/2-feet_y)*scale
    image.clip_composite_draw(left,bottom,width,height,angle,'h' if direction<0 else '',
                              x+dx*cos(angle)-dy*sin(angle),y+dx*sin(angle)+dy*cos(angle),
                              width*scale,height*scale)


def draw_legs(player, state, x, y):
    if state.startswith('jump_'):
        phase = ('jump_rise','jump_apex','jump_fall').index(state)
        data,image = player.action_data,player.action_image
        index = data['jump'][phase]
    else:
        data,image = (player.run_data,player.run_image) if state=='run' else (player.walk_data,player.walk_image)
        index = player.walk_frame
    draw_pose(data,image,data['frames'][index],x,y,player.face_dir,0)


def sword_at_grip(x, y, direction, angle, size, opacity):
    dx,dy = -direction*.52,-.85
    vx,vy = dx*cos(angle)-dy*sin(angle),dx*sin(angle)+dy*cos(angle)
    nx,ny = -vy,vx
    tip = (x+vx*36*size,y+vy*36*size)
    shoulder = (x+vx*6*size,y+vy*6*size)
    with blended():
        polygon((tip,(shoulder[0]+nx*2.5*size,shoulder[1]+ny*2.5*size),
                 (shoulder[0]-nx*2.5*size,shoulder[1]-ny*2.5*size)),(247,185,88),opacity*255)
        pico2d.draw_line(*shoulder,*tip,255,243,198,a=int(opacity*248))
        pico2d.draw_line(shoulder[0]-nx*4,shoulder[1]-ny*4,shoulder[0]+nx*4,shoulder[1]+ny*4,
                          198,145,76,a=int(opacity*255))


def draw_swap_prop(player, weapon, x, y, angle, exposed):
    if exposed <= 0:
        return
    size = .78+.22*exposed
    opacity = min(1.,exposed*2.3)
    direction = player.face_dir
    if weapon=='sword':
        sword_at_grip(x,y,direction,angle,size,opacity)
    elif weapon=='ring' and (player.halo is None or not player.halo.active):
        draw_halo(x,y-9*size,angle,size=27*size,opacity=opacity)
    elif weapon=='carbine':
        draw_at_grip(x,y,direction,angle,size,opacity)


def draw_swap(player, camera_x, state):
    swap = player.weapon_swap
    time = swap.elapsed
    direction = player.face_dir
    x,y = player.x-camera_x,player.feet_y
    index = 1 if time<.08 else 2 if time<.16 else 3 if time<.22 else 6 if time<.29 else 7
    data,image,frame = stance_frame('ring',index,riding=True)
    angle = direction*(-.08*smooth(time/.14)+.08*smooth((time-.2)/.15)) if state=='idle' else 0
    scale = 96/data['reference_height']
    ax,ay = frame['feet']
    hx,hy = frame['hand']
    dx,dy = (hx-ax)*scale*direction,(frame['rect'][3]-hy-ay)*scale
    palm_x,palm_y = x+dx*cos(angle)-dy*sin(angle),y+dx*sin(angle)+dy*cos(angle)
    if time<.16:
        weapon = swap.previous
        height = 1-smooth((time-.045)/.115)
        turn = -.85*(1-height)*direction
    else:
        weapon = swap.selected
        height = smooth((time-.17)/.145)
        turn = .72*(1-height)*direction
    grip_x = palm_x+(1-height)*16*direction
    grip_y = palm_y+(1-height)*11
    prop = (player,weapon,grip_x,grip_y,turn,height)
    # 수납함에 닿을 때는 몸 뒤로 가리고, 손에 쥔 무기만 앞으로 그린다.
    if height<.55:
        draw_swap_prop(*prop)
    if state=='idle':
        draw_pose(data,image,frame,x,y,direction,angle)
    else:
        # 이동·점프의 발 프레임은 살리고, 허리 위에서 장비를 바꾼다.
        line = y+36
        with blended((x-90,y-30,x+90,line)):
            draw_legs(player,state,x,y)
        with blended((x-90,line,x+90,y+114)):
            draw_pose(data,image,frame,x,y,direction,angle)
    if height>=.55:
        draw_swap_prop(*prop)
    glint = sin(smooth((time-.12)/.21)*pi)
    if glint>0:
        color = COLORS[swap.selected]
        with blended():
            glow(palm_x+3*direction,palm_y+6,16,color,alpha=121*glint)
            pico2d.draw_line(palm_x-6,palm_y+6,palm_x+6,palm_y+6,*color,a=int(177*glint))


def draw_weapon_icon(weapon,x,y,color):
    if weapon=='ring':
        pico2d.draw_circle(x,y,6,*color)
        pico2d.draw_circle(x,y,4,*color)
    elif weapon=='sword':
        segment((x-4,y-4),(x+5,y+5),color,2.5)
        segment((x-5,y),(x,y-5),color,1.5)
    else:
        segment((x-6,y+1),(x+7,y+1),color,3)
        segment((x-2,y+1),(x-3,y-4),color,2)
        segment((x-6,y+1),(x-6,y-2),color,2)


def draw_weapon_badge(player, small):
    weapon = player.weapon
    color = COLORS[weapon]
    swap = player.weapon_swap
    highlight = swap.highlight if swap is not None else 0
    pico2d.draw_rectangle(20,71,108,94,22,33,45,filled=True)
    if highlight>0:
        with blended():
            pico2d.draw_rectangle(20,71,108,94,*color,a=int(54*highlight),filled=True)
    pico2d.draw_rectangle(20,71,108,94,*(color if highlight>0 else (69,82,97)))
    pico2d.draw_rectangle(20,71,22,94,*color,filled=True)
    draw_weapon_icon(weapon,36,83,color)
    small.draw(50,82,NAMES[weapon],color)
