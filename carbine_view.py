"""축전총의 원화·손잡이 정렬·단발 반동과 짧은 에너지 궤적."""
import json
from math import cos, sin
from pathlib import Path
import pico2d
from effects import blended,glow,segment

ROOT=Path(__file__).resolve().parent/'assets/images'
_assets={}


def clear_resources():_assets.clear()


def art(name='items/capacitor_carbine'):
    if name not in _assets:
        data=json.loads((ROOT/(name+'.json')).read_text(encoding='utf8'))
        _assets[name]=(data,pico2d.load_image(str(ROOT/Path(name).parent/data['image'])))
    return _assets[name]


def draw_prop(x,y,width=110,name='items/capacitor_carbine',direction=1):
    data,image=art(name);l,b,w,h=data['rect']
    image.clip_composite_draw(l,b,w,h,0,'h' if direction<0 else '',x,y,width,width*h/w)


def firing_frame(player):
    if player.weapon!='carbine' or not player.is_attacking or player.attack_kind!='carbine':return None
    from context_motion_view import weapon_frame
    return weapon_frame(player,3 if player.attack_elapsed<.07 else 4 if player.attack_elapsed<.15 else 5)


def draw_carried(player,camera_x,draw_body):
    state=player.animation_state
    if player.weapon!='carbine' or state not in ('run','walk','jump_rise','jump_apex','jump_fall'):return
    if state=='run':dx,dy=((-25,48),(4,54),(6,57),(1,48),(3,57),(-21,50))[player.walk_frame]
    elif state=='walk':dx,dy=((-23,42),(-15,41),(-10,41),(-4,43),(0,42),(-2,42))[player.walk_frame]
    else:dx,dy=((-26,51),(-29,39),(-28,50))[('jump_rise','jump_apex','jump_fall').index(state)]
    hx=player.x-camera_x+dx*player.face_dir;hy=player.feet_y+dy
    draw_at_grip(hx,hy,player.face_dir)
    with blended((hx-4,hy-5,hx+4,hy+5)):draw_body()


def draw_at_grip(hx,hy,direction,angle=0,size=1,opacity=1):
    data,image=art();l,b,w,h=data['rect'];scale=data['draw_width']/w*size
    gx,gy=data['grip'];gx-=l;gy=data['source_size'][1]-gy-b
    dx,dy=(w/2-gx)*scale*direction,(h/2-gy)*scale
    if opacity != 1:image.opacify(opacity)
    try:
        image.clip_composite_draw(l,b,w,h,angle,'h' if direction<0 else '',
            hx+dx*cos(angle)-dy*sin(angle),hy+dx*sin(angle)+dy*cos(angle),w*scale,h*scale)
    finally:
        if opacity != 1:image.opacify(1)


def draw_shots(player,camera_x):
    with blended():
        for bolt in player.carbine_bolts:
            x,y=bolt.x-camera_x,bolt.y
            if bolt.active:
                length=min(27,bolt.travelled)
                segment((x-bolt.direction*length,y),(x,y),(255,194,83),3)
                segment((x-bolt.direction*length*.7,y),(x,y),(255,244,190),1)
                glow(x,y,7,(255,179,69),alpha=130)
            elif bolt.impact>0:
                t=bolt.impact/.16
                glow(x,y,14*(1-t)+3,(255,195,99),alpha=130*t)
                for dx,dy in ((-1,1),(1,1),(1,-1)):
                    segment((x+dx*3,y+dy*3),(x+dx*(12-7*t),y+dy*(12-7*t)),(255,215,136),1)
        if player.is_attacking and player.attack_kind=='carbine' and player.attack_elapsed<.065:
            x=player.x-camera_x+39*player.face_dir;y=player.feet_y+72
            glow(x,y,18,(255,185,69),alpha=130)
            segment((x,y),(x+player.face_dir*17,y),(255,238,175),3)
