"""독립 예비전원의 짧은 시동 뒤 상층 셔터를 권취한다."""
from power_doors import PowerDoor


class QuarantineWard:
    power_position=(224,96)
    guard_identity='hospital-shade-10'
    STARTUP_TIME=.18
    OPEN_TIME=1.0

    def __init__(self):
        self.activated=False
        self.guard_cleared=False
        self.gate=PowerDoor('hospital-ward-shutter',608,feet_y=192,height=236,
                            duration=self.OPEN_TIME-self.STARTUP_TIME)
        self.power_elapsed=0.0

    def update(self,dt):
        self.power_elapsed=min(self.OPEN_TIME,self.power_elapsed+max(0,dt)) if self.activated else 0
        self.gate.progress=max(0,min(1,(self.power_elapsed-self.STARTUP_TIME)/self.gate.duration))

    @property
    def solids(self):
        return [] if self.gate.is_open else [self.gate.solid]

    def snapshot(self):
        # 네 번째 값은 예전 해치 기록 자리다. 과거 스냅샷을 읽되 바닥에는 적용하지 않는다.
        return self.activated,self.guard_cleared,self.gate.progress,0.0,self.power_elapsed

    def restore(self,state,part_removed=False):
        if state is not None:
            self.activated,self.guard_cleared,progress=state[:3]
            self.power_elapsed=(state[4] if len(state)>4 else
                                self.STARTUP_TIME+progress*self.gate.duration if self.activated else 0)
            self.update(0)
        else:
            self.activated=self.guard_cleared=part_removed
            self.power_elapsed=self.OPEN_TIME if part_removed else 0
            self.update(0)

    def stabilize(self,part_removed=False):
        self.power_elapsed=self.OPEN_TIME if self.activated else 0
        self.update(0)
