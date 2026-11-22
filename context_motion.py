"""이동 판정과 분리한 탑승·설비 조작·봉쇄의 상황별 몸동작."""
from dataclasses import dataclass


@dataclass
class ContextMotion:
    kind: str
    duration: float
    direction: int
    elapsed: float=0.

    @property
    def frame(self):
        return self.ride_frame if self.uses_equipped_stance else self.interaction_frame

    def update(self,dt):
        self.elapsed+=max(0,dt)
        if self.elapsed<self.duration-1e-8:return True
        if self.kind=='lift':
            self.elapsed=max(0,self.elapsed-self.duration);self.kind='arrive';self.duration=.28
            return self.elapsed<self.duration
        return False

    @property
    def interruptible(self):return self.kind in ('arrive','console')

    @property
    def uses_equipped_stance(self):return self.kind in ('lift','arrive')

    @property
    def ride_frame(self):
        if self.kind=='arrive':return 6 if self.elapsed<.1 else 1 if self.elapsed<.18 else 7
        t=max(0,min(1,self.elapsed/self.duration))
        for end,frame in ((.055,0),(.12,1),(.21,2),(.29,3),(.74,4),(.82,3),(.94,5),(1.01,6)):
            if t<end:return frame
        return 6

    @property
    def interaction_frame(self):
        if self.kind=='console':return 0 if self.elapsed<.08 else 1 if self.elapsed<.27 else 2
        if self.kind=='seal':return 1 if self.elapsed<.3 else 3 if self.elapsed<.7 else 4 if self.elapsed<1.65 else 5
        return 0
