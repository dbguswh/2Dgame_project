"""추가8포즈를 실제 발바닥 기준에 맞추며 장착 무기는 덧그리지 않는다."""
import json
from pathlib import Path
import pico2d

ROOT=Path(__file__).resolve().parent/'assets/images/characters'
_image=_data=None


def clear_resources():
    global _image,_data
    _image=_data=None


def draw_context(player,camera_x):
    global _image,_data
    motion=player.context_motion
    if motion is None:return False
    if _image is None:
        _data=json.loads((ROOT/'player_interactions.json').read_text(encoding='utf8'))
        _image=pico2d.load_image(str(ROOT/_data['image']))
    f=_data['frames'][motion.frame];l,b,w,h=f['rect'];ax,ay=f['feet'];s=96/_data['reference_height']
    direction=motion.direction
    _image.clip_composite_draw(l,b,w,h,0,'h' if direction<0 else '',
        player.x-camera_x+(w/2-ax)*s*direction,player.feet_y+(h/2-ay)*s,w*s,h*s)
    return True
