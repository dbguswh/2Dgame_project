"""다음 구역의 실제 플레이 화면을 관리소에서 재사용한다."""
from pathlib import Path
import pico2d

ROOT=Path(__file__).resolve().parent/'assets/images/previews'
_images={}


def clear_resources():
    _images.clear()


def draw_preview(stage_id,left,bottom,width,height):
    if stage_id not in ('hospital','substation'):return
    if stage_id not in _images:_images[stage_id]=pico2d.load_image(str(ROOT/(stage_id+'.png')))
    image=_images[stage_id]
    # 실제 게임 화면의 플레이 영역(발판 위)을 원래 비율로 표시한다.
    image.clip_draw(0,96,960,444,left+width/2,bottom+height/2,width,height)
    pico2d.draw_rectangle(left,bottom,left+width,bottom+height,75,96,111)
