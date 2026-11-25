"""실제 충돌 외곽에 맞춘 옥상 환기구의 금속 프레임·반사 경고띠."""

import pico2d
from effects import blended, polygon, segment

STEEL=(177,194,196)
AMBER=(240,190,83)


def draw_cover(solid,camera_x):
    a,b=solid.left-camera_x,solid.right-camera_x
    y,top=solid.bottom,solid.top
    # 발판/난간의 가는 선과 구별되는 두꺼운 외곽과 밝은 전면 재질.
    pico2d.draw_rectangle(a,y,b,top,13,23,30,filled=True)
    pico2d.draw_rectangle(a+2,y+2,b-2,top-2,100,126,137,filled=True)
    polygon(((a+2,top-2),(b-2,top-2),(b-7,top-7),(a+7,top-7)),(199,211,202))
    pico2d.draw_rectangle(a+7,y+11,b-7,top-10,20,37,46,filled=True)
    for dy in range(13,round(top-y)-11,4):
        segment((a+9,y+dy),(b-9,y+dy),(137,164,172),2)
    for left,right in ((a+2,a+6),(b-6,b-2)):
        pico2d.draw_rectangle(left,y+3,right,top-6,157,179,183,filled=True)
    # 경고색은 반사 도장이다. 광원·아이템·조작 가능한 설비가 아니다.
    warning_band(a+6,b-6,y+3,y+9)
    for x in (a+4,b-4):
        for yy in (y+4,top-8):
            pico2d.draw_circle(round(x),round(yy),1,223,230,218,filled=True)
    segment((a,top),(b,top),STEEL,2)
    segment((a,y),(b,y),(11,20,28),2)


def warning_band(a,b,bottom,top):
    pico2d.draw_rectangle(a,bottom,b,top,*AMBER,filled=True)
    with blended((a,bottom,b,top)):
        for x in range(round(a)-8,round(b)+8,10):
            polygon(((x,bottom),(x+4,bottom),(x+10,top),(x+6,top)),(33,37,34))


def draw_reflectors(solid,camera_x,player):
    """어둠 마스크 뒤에도 좁은 반사띠만 표시한다. 전투 빛 판정은 추가하지 않는다."""
    a,b=solid.left-camera_x,solid.right-camera_x
    if b<0 or a>960:return
    # 가까우면 랜턴으로 드러난 본체를 사용해 플레이어 그림 위에 덧그리지 않는다.
    if abs(player.x-(solid.left+solid.right)/2)<72 and player.feet_y<solid.top:return
    y,top=solid.bottom,solid.top
    with blended():
        segment((a+2,top),(b-2,top),(168,190,190),2)
        for x,direction in ((a+2,1),(b-2,-1)):
            segment((x,top),(x+direction*8,top),AMBER,3)
            segment((x,top-2),(x,top-8),AMBER,2)
        warning_band(a+6,b-6,y+3,y+7)

