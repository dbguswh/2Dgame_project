"""직접 처치한 적의 최초 보상. 재출현·점등 소멸에는 중복 지급하지 않는다."""

from dataclasses import dataclass

KILL_REWARDS = {'shade': 10, 'wraith': 15, 'brute': 20, 'guardian': 80}


@dataclass
class RewardPopup:
    x: float
    y: float
    amount: int
    remaining: float = 1.25


def update_popups(player, delta_time):
    for popup in player.reward_popups:
        popup.remaining = max(0, popup.remaining-max(0, delta_time))
    player.reward_popups[:] = [p for p in player.reward_popups if p.remaining > 0]


def claim_kill_rewards(player, stage, enemies):
    total = 0
    for enemy in enemies:
        key = (stage.stage_id, enemy.identity)
        if (enemy.alive or not enemy.death_by_hit or key in player.rewarded_enemies):
            continue
        amount = KILL_REWARDS.get(getattr(enemy, 'kind', 'shade'), 10)
        player.rewarded_enemies.add(key)
        player.money += amount
        player.reward_popups.append(RewardPopup(enemy.x, enemy.feet_y+105, amount))
        total += amount
    return total


def draw_rewards(player, camera_x, font):
    import pico2d
    for popup in player.reward_popups:
        x = popup.x-camera_x
        if not 0 <= x <= 960:
            continue
        y = min(410, popup.y+(1.25-popup.remaining)*16)
        x = max(12, min(865, x-35))
        pico2d.draw_rectangle(x-5, y-12, x+90, y+12, 9, 17, 25, filled=True)
        font.draw(x, y, f'처치 +{popup.amount}G', (255, 212, 125))
