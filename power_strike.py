"""광검 충전 강공격의 시간·피해와 지형으로 제한한 판정."""
from dataclasses import dataclass
from combat import front_box

CHARGE_TIME=.6
DAMAGE=70
COOLDOWN=2.0
RECOVERY=.25
ARMOR_BREAK=1.6
STAGGER=.8
REACH=112
FRAME_ENDS=(.10,.18,.25,.34,.49,.66)
POSES=(1,2,3,4,5,5)


@dataclass
class HeavyCharge:
    direction:int
    elapsed:float=0

    def advance(self,dt):
        self.elapsed=min(CHARGE_TIME,self.elapsed+max(0,dt))

    @property
    def ready(self):
        return self.elapsed>=CHARGE_TIME-1e-8


def attack_box(x,feet,direction,solids):
    box=front_box(x,direction,12,12+REACH,feet+12,feet+112,solids)
    if box is None:return None
    left,bottom,right,top=box
    for s in solids:
        if left<s.right and right>s.left and bottom<=s.bottom<top:top=s.bottom
    return (left,bottom,right,top) if top>bottom else None
