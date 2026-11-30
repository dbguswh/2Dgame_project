"""핵 수호자 막타 연출의 시계와 카메라."""

from dataclasses import dataclass, replace

from combat_feedback import Impact
from physics import camera_offset
from window import SCREEN_WIDTH


DURATION = 2.15
KNEEL_AT = .92
BREAK_AT = 1.24


def ease(start, end, value):
    t = min(1, max(0, (value-start)/(end-start)))
    return t*t*(3-2*t)


@dataclass
class GuardianFinish:
    guardian: object
    starting_camera: float
    impact: Impact
    elapsed: float = 0.0

    @classmethod
    def begin(cls, guardian, stage, player):
        dash = player.finisher_motion
        center = dash.origin_x if dash is not None else player.x
        camera = stage.camera_position(player, camera_offset(center,stage.width,SCREEN_WIDTH))
        impact = guardian.impact or Impact(guardian.x,guardian.feet_y+64,guardian.hit_direction,lethal=True)
        return cls(guardian,camera,replace(impact,age=0.0))

    @property
    def active(self):
        return self.elapsed < DURATION

    @property
    def focus(self):
        return ease(.07,.52,self.elapsed)*(1-ease(1.55,DURATION,self.elapsed))

    def camera(self, stage, player):
        boss = self.guardian
        current = player.finisher_motion
        center = current.origin_x if current is not None else player.x
        normal = stage.camera_position(player,camera_offset(center,stage.width,SCREEN_WIDTH))
        origin = self.starting_camera+(normal-self.starting_camera)*ease(1.52,DURATION,self.elapsed)
        target = stage.camera_position(player,camera_offset(boss.x,stage.width,SCREEN_WIDTH))
        return origin+(target-origin)*self.focus

    def advance(self, dt):
        def world_clock(t):
            # 막타를 잡아 둔 뒤 주변 동작만 느리게 이어 간다.
            return .27*min(.94,max(0,t-.09))+.55*max(0,t-1.03)

        before = self.elapsed
        self.elapsed = min(DURATION, self.elapsed+max(0,dt))
        self.impact.age = .43*max(0,self.elapsed-.05)
        return world_clock(self.elapsed)-world_clock(before)
