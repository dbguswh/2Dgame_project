"""이동 판정과 분리한 탑승·설비 조작·봉쇄의 상황별 몸동작."""
from dataclasses import dataclass
from math import sin,pi


@dataclass
class ContextMotion:
    kind: str
    duration: float
    direction: int
    elapsed: float=0.

    @property
    def frame(self):
        t=self.elapsed
        if self.kind=='lift':
            return 0 if t<.12 else 1 if t<.3 else 3 if t>=self.duration-.22 else 2
        if self.kind=='arrive':return 3 if t<.12 else 7
        if self.kind=='seal':return 4 if t<.3 else 5 if t<.7 else 6 if t<1.65 else 7
        return 4 if t<.24 else 7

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
    def lean(self):
        # 무릎/손 포즈를 교체하지 않고 발을 축으로1도 미만만 중심을 잡는다.
        if self.kind=='lift':return sin(2*pi*min(1,self.elapsed/self.duration))*.012*self.direction
        return 0.

    @property
    def interaction_frame(self):
        if self.kind=='console':return 0 if self.elapsed<.08 else 1 if self.elapsed<.27 else 2
        if self.kind=='seal':return 1 if self.elapsed<.3 else 3 if self.elapsed<.7 else 4 if self.elapsed<1.65 else 5
        return 0
