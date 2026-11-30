"""핵 수호자의 돌진 경로와 도약 착지 좌표를 공격 전에 고정한다."""

from dataclasses import dataclass


RUSH_HALF_WIDTH = 31
RUSH_HEIGHT = 48
LAND_HEIGHT = 84
LAND_TIME = .24


@dataclass(frozen=True)
class GuardianManeuver:
    kind: str
    origin: float
    target: float
    floor: float
    windup: float
    travel: float
    radius: int = 0
    height: int = 0

    @classmethod
    def aim(cls, kind, x, floor, target, bounds, phase):
        left, right = bounds
        facing = 1 if target > x else -1
        second = phase == 2
        if kind == 'rush':
            end = max(left,min(right,x+facing*(405 if second else 346)))
            return cls(kind,x,end,floor,.56 if second else .72,.49 if second else .52)
        # 도약은 착지 지점이 화면에 남으면서도 밖으로 나갈 시간을 준다.
        limit = 360 if second else 300
        end = max(left,min(right,x+max(-limit,min(limit,target-x))))
        return cls(kind,x,end,floor,.72 if second else .88,.53 if second else .62,
                   radius=92 if second else 79,height=114 if second else 97)

    def rush_box(self, start, end):
        return min(start,end)-RUSH_HALF_WIDTH,self.floor,max(start,end)+RUSH_HALF_WIDTH,self.floor+RUSH_HEIGHT

    @property
    def danger_box(self):
        if self.kind=='rush':
            return self.rush_box(self.origin,self.target)
        return self.target-self.radius,self.floor,self.target+self.radius,self.floor+LAND_HEIGHT

    def position(self, elapsed):
        if elapsed>=self.travel:return self.target,self.floor
        t = max(0,min(1,elapsed/self.travel))
        progress = t*t*(3-2*t) if self.kind=='rush' else t
        return self.origin+(self.target-self.origin)*progress,self.floor+4*self.height*t*(1-t)
