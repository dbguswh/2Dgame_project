"""전투와 분리된 도시 송전·침입자 소멸·결과 화면의 시간표."""
from dataclasses import dataclass


CORE_POWER_LINK_AT = 1.35


def clamp(value):return max(0.,min(1.,value))


@dataclass
class RestorationEnding:
    elapsed: float=0.
    paused: bool=False
    DURATION=8.4
    RESTORE_START=1.
    RESTORE_TIME=4.2

    @property
    def ready(self):return self.elapsed>=self.DURATION

    @property
    def power(self):return clamp((self.elapsed-self.RESTORE_START)/self.RESTORE_TIME)

    @property
    def clear_opacity(self):return clamp((self.elapsed-6.6)/.8)

    def update(self,dt):
        if not self.paused:self.elapsed=min(self.DURATION,self.elapsed+max(0,dt))

    def skip(self):
        if self.elapsed<1 or self.paused:return False
        self.elapsed=self.DURATION
        return True

    def light_at(self,x):
        # 조명탑 x680에서 양쪽으로 실제 화면상의 전력이 퍼진다.
        distance=abs(x-680)/680
        return clamp((self.power*1.15-distance)/.15)

    def shadow_opacity(self,x):
        arrival=self.RESTORE_START+self.RESTORE_TIME*(abs(x-680)/680)/1.15
        return 1-clamp((self.elapsed-arrival)/1.)
