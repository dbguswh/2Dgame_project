"""장착 무기를 유지한 대기·조작 자세를 같은 발 기준으로 연결한다."""
import json
from pathlib import Path
import pico2d

ROOT=Path(__file__).resolve().parent/'assets/images/characters'
_assets={}


def clear_resources():
    _assets.clear()


def weapon_frame(player,index=0,riding=False):
    if player.weapon=='carbine' and not riding and player.context_motion is not None and player.context_motion.kind=='seal':
        index={1:1,3:2,4:2,5:0}.get(index,index)
    return stance_frame(player.weapon,index,riding)


def stance_frame(weapon,index,riding=False):
    key=('lift' if riding else 'interact',weapon)
    if key not in _assets:
        data=json.loads((ROOT/f'player_{key[0]}_{weapon}.json').read_text(encoding='utf8'))
        _assets[key]=(data,pico2d.load_image(str(ROOT/data['image'])))
    data,image=_assets[key]
    return data,image,data['frames'][index]


def hand_offset(player,index=0,riding=False):
    data,_,f=weapon_frame(player,index,riding);s=96/data['reference_height']
    ax,ay=f['feet'];hx,hy=f['hand'];h=f['rect'][3]
    return (hx-ax)*s,(h-hy-ay)*s


def lantern_position(player):
    motion=player.context_motion
    data,_,f=weapon_frame(player,motion.frame if motion is not None else 0)
    s=96/data['reference_height'];ax,ay=f['feet'];hx,hy=f['lantern'];h=f['rect'][3]
    return player.x+(hx-ax)*s*player.face_dir,player.feet_y+(h-hy-ay)*s


def flash_origin(player):
    data,_,f=weapon_frame(player,1)
    s=96/data['reference_height'];ax,ay=f['feet']
    return player.x+(414-ax)*s*player.face_dir,player.feet_y+(512-175-ay)*s


def draw_context(player,camera_x):
    motion=player.context_motion
    riding=False
    if motion is not None:
        index=motion.frame
        if motion.uses_equipped_stance:
            riding=index not in (0,7)
            if not riding:index=0
    elif player.bomb_aim is not None:index=0
    elif player.is_attacking and player.attack_kind in ('flash','bomb'):
        index=1 if player.attack_elapsed<.18 else 2 if player.attack_elapsed<.26 else 0
    elif player.light_cast>0:index=0 if player.light_cast>.12 else 2 if player.light_cast>.04 else 0
    else:return False
    data,image,f=weapon_frame(player,index,riding)
    l,b,w,h=f['rect'];ax,ay=f['feet'];s=96/data['reference_height']
    direction=motion.direction if motion is not None else player.face_dir
    def body():
        image.clip_composite_draw(l,b,w,h,0,'h' if direction<0 else '',
            player.x-camera_x+(w/2-ax)*s*direction,player.feet_y+(h/2-ay)*s,w*s,h*s)
    body()
    from halo_view import draw_carried_halo
    draw_carried_halo(player,camera_x,body,hand_offset(player,index,riding))
    return True
