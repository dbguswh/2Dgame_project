"""공격 강화·보호막의 독립 수명과 한 번 차단 규칙."""

from dataclasses import dataclass

from inventory import ATTACK_BOOST, SHIELD


BOOST_DURATION = 8.0
BOOST_MULTIPLIER = 1.5
SHIELD_DURATION = 6.0
SHIELD_BREAK_TIME = 0.35


@dataclass
class ItemEffects:
    attack_remaining: float = 0.0
    shield_remaining: float = 0.0
    shield_flash: float = 0.0
    shield_activation: float = 0.0
    clock: float = 0.0
    boost_duration: float = BOOST_DURATION

    @property
    def damage_multiplier(self):
        return BOOST_MULTIPLIER if self.attack_remaining > 0 else 1.0

    def activate(self, slot, boost_duration=BOOST_DURATION):
        if slot == ATTACK_BOOST and self.attack_remaining <= 0:
            self.boost_duration = boost_duration
            self.attack_remaining = boost_duration
            return True
        if slot == SHIELD and self.shield_remaining <= 0:
            self.shield_remaining = SHIELD_DURATION
            self.shield_activation = .25
            return True
        return False

    def update(self, delta_time):
        dt = max(0.0, delta_time)
        self.clock += dt
        self.attack_remaining = max(0.0, self.attack_remaining - dt)
        self.shield_remaining = max(0.0, self.shield_remaining - dt)
        self.shield_flash = max(0.0, self.shield_flash - dt)
        self.shield_activation = max(0.0, self.shield_activation - dt)

    def absorb_attack(self):
        if self.shield_remaining <= 0:
            return False
        self.shield_remaining = 0.0
        self.shield_activation = 0.0
        self.shield_flash = SHIELD_BREAK_TIME
        return True

    def clear(self):
        self.attack_remaining = self.shield_remaining = 0.0
        self.shield_flash = self.shield_activation = self.clock = 0.0
        self.boost_duration = BOOST_DURATION
