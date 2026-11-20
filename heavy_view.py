"""충전 상태와 실제 사거리 안에서만 그리는 광검 강공격 잔광."""
import pico2d
from effects import blended,glow
from power_strike import CHARGE_TIME,attack_box


def draw_heavy(player,camera_x=0):
    charge=player.heavy_charge
    if charge is not None:
        x=round(player.x-camera_x-player.face_dir*36);y=round(player.feet_y+42)
        ratio=charge.elapsed/CHARGE_TIME
        color=(148,232,231) if charge.ready else (245,196,103)
        pico2d.draw_rectangle(x-4,y,x+4,y+30,16,24,32,filled=True)
        pico2d.draw_rectangle(x-2,y+2,x+2,y+2+26*ratio,*color,filled=True)
        pico2d.draw_rectangle(x-4,y,x+4,y+30,*color)
        if charge.ready:
            with blended():glow(x,y+30,9,color,alpha=140)
    if not player.is_attacking or player.attack_kind!='heavy':return
    t=player.attack_elapsed
    if not .14<=t<.40:return
    area=attack_box(player.x,player.feet_y,player.face_dir,player.solids)
    if area is None:return
    left,bottom,right,top=area
    # 사선이 벽과 천장에 잘린 실제 영역을 벗어나지 않는다.
    x1,x2=(left,right) if player.face_dir>0 else (right,left)
    fade=max(0,1-abs(t-.24)/.16)
    with blended():
        for offset in (-2,0,2):
            pico2d.draw_line(x1-camera_x,top-4-offset,x2-camera_x,bottom+4+offset,
                              255,221,151,int(190*fade))
