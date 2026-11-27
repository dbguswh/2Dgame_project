"""광검의 초기 사거리와 벽·발판으로 제한한 근접 판정."""

from combat import front_box


SWORD_REACH = 80
AIR_SWORD_DROP = 32


def dash_slash_box(x, move, solids):
    """이번 이동 구간과 칼끝을 함께 검사해 낮은 프레임에서도 타격을 놓치지 않는다."""
    bottom,top=move.floor_y+12,move.floor_y+88
    direction=move.strike_direction
    reach=32 if move.travel else 72
    previous=x if move.previous_x is None or not move.travel else move.previous_x
    sweep_start=min(x,previous) if direction>0 else max(x,previous)
    sweep_end=max(x,previous) if direction>0 else min(x,previous)
    box=front_box(sweep_start,direction,0,abs(sweep_end-sweep_start)+reach,bottom,top,solids)
    if box is None:return None
    left,_,right,_=box
    for solid in solids:
        if left<solid.right and right>solid.left and bottom<=solid.bottom<top:
            top=solid.bottom
    return (left,bottom,right,top) if top>bottom else None


def sword_box(x, feet_y, direction, air, solids, rising=False):
    bottom = feet_y - AIR_SWORD_DROP if air else feet_y + 12
    top = feet_y + 48 if air else feet_y + (112 if rising else 80)
    box = front_box(x, direction, 12, 12 + SWORD_REACH, bottom, top, solids)
    if box is None:
        return None
    left, bottom, right, top = box
    if air:
        for solid in solids:
            if left < solid.right and right > solid.left and bottom < solid.top <= feet_y:
                bottom = solid.top
    else:
        for solid in solids:
            if left < solid.right and right > solid.left and feet_y + 12 <= solid.bottom < top:
                top = solid.bottom
    return (left, bottom, right, top) if top > bottom else None
