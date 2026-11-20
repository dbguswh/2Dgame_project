"""독립 예비전원으로 여는 상층 셔터와 퓨즈 분리 시 열리는 귀환 해치."""
from physics import Solid
from power_doors import PowerDoor


class QuarantineWard:
    power_position=(224,96)
    guard_identity='hospital-shade-10'
    hatch_solid=Solid(448,268,544,288,True)
    hatch_position=(496,288)

    def __init__(self):
        self.activated=False
        self.guard_cleared=False
        self.gate=PowerDoor('hospital-ward-shutter',608,feet_y=192,height=236,duration=1)
        self.hatch_progress=0.0

    @property
    def hatch_open(self):return self.hatch_progress>=1-1e-8

    def update(self,dt,part_removed):
        self.gate.update(dt,self.activated)
        if part_removed:self.hatch_progress=min(1,self.hatch_progress+max(0,dt)/.8)

    @property
    def solids(self):
        result=[]
        if not self.gate.is_open:result.append(self.gate.solid)
        if not self.hatch_open:result.append(self.hatch_solid)
        return result

    def snapshot(self):
        return self.activated,self.guard_cleared,self.gate.progress,self.hatch_progress

    def restore(self,state,part_removed=False):
        if state is not None:
            self.activated,self.guard_cleared,self.gate.progress,self.hatch_progress=state
        else:
            self.activated=self.guard_cleared=part_removed
            self.gate.progress=self.hatch_progress=1 if part_removed else 0

    def stabilize(self,part_removed):
        self.gate.progress=1 if self.activated else 0
        self.hatch_progress=1 if part_removed else 0
