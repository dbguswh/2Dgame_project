"""The guardian's one-time arena-wide counterattack."""

from combat import overlaps


WARNING_TIME = 2.2
STRIKE_TIME = .42
BEAT_TIME = WARNING_TIME + STRIKE_TIME
EXPOSURE_TIME = 3.1


class PowerBackflow:
    def __init__(self, left, right, floor, player_x, boss_x):
        width = (right-left)/3
        self.edges = (left,left+width,left+2*width,right)
        self.floor = floor
        player_lane = self.lane_at(player_x)
        first = (0 if boss_x<self.edges[1]+width/2 else 2) if player_lane==1 else 1
        # End toward the guardian so the exposed shell can be reached in time.
        candidates = (lane for lane in range(3) if abs(lane-first)==1)
        second = min(candidates,key=lambda lane: abs(left+(lane+.5)*width-boss_x))
        self.sequence = (first,second)
        self.elapsed = 0.
        self.hit = False

    def lane_at(self, x):
        return 0 if x<self.edges[1] else 1 if x<self.edges[2] else 2

    @property
    def step(self):
        return min(len(self.sequence)-1,int(self.elapsed/BEAT_TIME))

    @property
    def safe_lane(self):
        return self.sequence[self.step]

    @property
    def clock(self):
        return self.elapsed-self.step*BEAT_TIME

    @property
    def warning(self):
        return self.clock<WARNING_TIME-1e-8

    @property
    def finished(self):
        return self.elapsed>=len(self.sequence)*BEAT_TIME-1e-8

    def advance(self, dt):
        previous = self.step
        self.elapsed = min(len(self.sequence)*BEAT_TIME,self.elapsed+max(0,dt))
        if self.step!=previous:
            self.hit = False

    def hazard(self, bounds):
        if self.warning or self.finished or self.hit:
            return None
        for i,(left,right) in enumerate(zip(self.edges,self.edges[1:])):
            if i!=self.safe_lane:
                column = (left,self.floor,right,540)
                if overlaps(column,bounds):
                    return column
        return None
