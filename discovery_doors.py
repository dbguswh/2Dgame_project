"""필수 길을 바꾸지 않는 두 고정 선택 공간의 입구."""
import pico2d
from effects import blended,glow,segment

DOORS={'residential':('workshop',1728,96),'hospital':('control',2080,96)}
_assets={}


def clear_resources():_assets.clear()


def draw_door_art(kind,x,y):
    if kind=='workshop':
        from carbine_view import draw_prop,art
        data,_=art('environments/workshop_entrance')
        _,_,width,height=data['rect']
        draw_prop(x,y+70,140*width/height,'environments/workshop_entrance')
        return
    import json
    from pathlib import Path
    root=Path(__file__).resolve().parent/'assets/images/environments'
    if kind not in _assets:
        data=json.loads((root/'discovery_doors.json').read_text(encoding='utf8'))[kind]
        _assets[kind]=(pico2d.load_image(str(root/data['image'])),data)
    image,data=_assets[kind]
    image.clip_draw(*data['clip'],x,y+66,*data['draw_size'])


def room_available(stage):
    return stage.stage_id!='hospital' or stage.parts['B']


def nearby_room(stage,player):
    door=DOORS.get(stage.stage_id)
    if door is None or not room_available(stage):return None
    kind,x,y=door
    if (abs(player.x-x)<=36 and abs(player.feet_y-y)<=8 and player.motion.on_ground
            and not player.is_attacking and player.light_cast<=0
            and player.bomb_aim is None and player.halo_aim is None and player.heavy_charge is None
            and not getattr(stage,'controls_locked',False)):
        return kind
    return None


def room_prompt(stage,player):
    kind=nearby_room(stage,player)
    if kind is None:return None
    _,x,y=DOORS[stage.stage_id]
    return x,y,'들어가기' if kind=='workshop' else 'E: 낡은 제어실 살펴보기'


def draw_doors(stage,camera_x,cues_only=False):
    door=DOORS.get(stage.stage_id)
    if door is None:return
    kind,wx,y=door;x=wx-camera_x
    if not -75<x<1035:return
    enabled=room_available(stage)
    color=(241,184,96) if kind=='workshop' else (116,199,207) if enabled else (117,123,119)
    if cues_only:
        if kind=='workshop':
            draw_workshop_marker(x,y)
            return
        with blended():
            glow(x+36,y+87,12,color,alpha=75)
            segment((x+30,y+95),(x+42,y+95),color,2)
        return
    draw_door_art(kind,x,y)
    # 실제 방 원화의 문을 잘라 표시하며, 조작 지점/단서는 원래 위치를 유지한다.
    with blended():
        glow(x+36,y+87,9,color,alpha=60)
        segment((x+30,y+95),(x+42,y+95),color,2)
    if not enabled:
        segment((x-16,y+53),(x+16,y+53),(136,114,97),5)
    return


def draw_workshop_marker(x,y):
    from menu_ui import body_font
    with blended():
        glow(x+34,y+96,59,(244,173,76),alpha=91)
        glow(x+11,y+4,83,(247,174,76),alpha=85,squash=.18)
        glow(x+34,y+96,18,(255,206,116),alpha=120)
    segment((x-29,y+144),(x-29,y+152),(172,126,72),2)
    segment((x+29,y+144),(x+29,y+152),(172,126,72),2)
    pico2d.draw_rectangle(x-61,y+151,x+61,y+180,62,42,24,filled=True)
    pico2d.draw_rectangle(x-58,y+154,x+58,y+177,19,21,24,filled=True)
    pico2d.draw_rectangle(x-61,y+151,x+61,y+180,177,131,76)
    for offset in (-54,54):pico2d.draw_circle(x+offset,y+165,2,210,163,96,filled=True)
    body_font().draw(x-47,y+166,'낡은 정비실',(252,222,166))
