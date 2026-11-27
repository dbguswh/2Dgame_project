"""S 왕복 베기는 실제 이동으로 적을 지나쳐 출발점으로 돌아온다."""

from dataclasses import dataclass, field
from math import sqrt

from physics import GRAVITY

TAKEOFF = .02
TURN = .16
RETURN = .22
ARRIVE = .365
DURATION = .49
STANDING_STRIKE = (.065,.21)
COOLDOWN = 2.2
HOP_HEIGHT = 14
BASE_TRAVEL = 152
MAX_TRAVEL = 272
MIN_TRAVEL = 24
PASS_CLEARANCE = 24


def burst_progress(t):
    t = max(0, min(1, t))
    return 1-(1-t)**2


@dataclass
class DashSlash:
    origin_x: float
    floor_y: float
    direction: int
    travel: float | None = None
    previous_x: float | None = None
    turn_x: float | None = None
    blocked: set = field(default_factory=set)
    returning: bool = False

    def _safe_distance(self, motion, solids, area_width, margin):
        half = motion.width / 2
        floor = sorted((s.left,s.right) for s in solids if abs(s.top-self.floor_y)<.01)
        # 인접한 타일과 표면 높이가 같은 발판은 하나의 지지면으로 본다.
        connected = []
        for left,right in floor:
            if connected and left <= connected[-1][1]:
                connected[-1][1] = max(right,connected[-1][1])
            else:
                connected.append([left,right])
        for left,right in connected:
            if left+half <= self.origin_x <= right-half:
                edge = min(right-half,area_width-margin) if self.direction>0 else max(left+half,margin)
                distance = min(MAX_TRAVEL,(edge-self.origin_x)*self.direction)
                break
        else:
            return 0.
        for solid in solids:
            if solid.one_way or solid.top <= self.floor_y or solid.bottom >= self.floor_y+motion.height:
                continue
            wall = solid.left-half if self.direction>0 else solid.right+half
            gap = (wall-self.origin_x)*self.direction
            if 0 <= gap < distance:
                distance = gap
        return distance if distance >= MIN_TRAVEL else 0.

    def _travel_distance(self, motion, available, targets):
        clearances = []
        for left,bottom,right,_ in targets:
            center = ((left+right)/2-self.origin_x)*self.direction
            if center <= 0 or abs(bottom-self.floor_y)>32:
                continue
            rear_edge = right if self.direction>0 else left
            clearance = (rear_edge-self.origin_x)*self.direction + motion.width/2 + PASS_CLEARANCE
            if clearance <= available:
                clearances.append((center,clearance))
        distance = min(BASE_TRAVEL,available)
        if clearances:
            distance = max(distance,min(clearances)[1])
        return distance

    def advance(self,motion,elapsed,solids,area_width,margin,targets):
        self.previous_x = motion.x
        if elapsed < TAKEOFF:
            return 0.
        if self.travel is None:
            available = self._safe_distance(motion,solids,area_width,margin)
            self.travel = self._travel_distance(motion,available,targets)
            if self.travel and motion.on_ground:
                motion.velocity_y = sqrt(2*GRAVITY*HOP_HEIGHT)
                motion.on_ground = False
        if elapsed >= RETURN and not self.returning:
            self.returning = True
        if elapsed < RETURN:
            target = self.origin_x + self.direction*self.travel*burst_progress((elapsed-TAKEOFF)/(TURN-TAKEOFF))
        else:
            if self.turn_x is None:
                # 실제 닿은 위치를 기록한다. 이동 중 닫힌 문을 가정으로 지나치지 않는다.
                self.turn_x = motion.x
            fraction = burst_progress((elapsed-RETURN)/(ARRIVE-RETURN))
            target = self.turn_x + (self.origin_x-self.turn_x)*fraction
        return target-motion.x

    @property
    def strike_direction(self):
        return -self.direction if self.returning else self.direction

    @property
    def trail_origin(self):
        return self.turn_x if self.returning and self.turn_x is not None else self.origin_x

    def can_retry(self, identity, box):
        if identity not in self.blocked:
            return True
        center = (box[0]+box[2])/2
        return self.returning and (self.turn_x-center)*self.direction > 0
