"""무기 선택은 즉시 적용하고, 허리에서 무기를 꺼내는 동작을 따로 재생한다."""

from dataclasses import dataclass


NAMES = {'sword': '광검', 'ring': '광륜', 'carbine': '축전총'}
SWAP_TIME = .38
HIGHLIGHT_TIME = 1.02


@dataclass
class WeaponSwap:
    previous: str
    selected: str
    elapsed: float = 0.

    @property
    def posing(self):
        return self.elapsed < SWAP_TIME

    @property
    def highlight(self):
        return min(1., max(0.,(HIGHLIGHT_TIME-self.elapsed)/.52))

    def advance(self, dt):
        self.elapsed += max(0.,dt)
        return self.elapsed < HIGHLIGHT_TIME

    def finish_pose(self):
        self.elapsed = max(self.elapsed,SWAP_TIME)
