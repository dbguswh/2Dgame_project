"""복구 후 관리소의 코어 강화와 선택 보급 구매 규칙."""

from dataclasses import dataclass
from inventory import MEDKIT, ATTACK_BOOST, LIGHT_BOMB, SHIELD, ITEM_NAMES, STACK_LIMIT


UPGRADE_COST = 2
CAPACITY, FOCUS, SPREAD = 'capacity', 'focus', 'spread'


@dataclass(frozen=True)
class CoreUpgrade:
    key: str
    name: str
    before: str
    after: str
    description: str


CORE_UPGRADES = (
    CoreUpgrade(CAPACITY, '축전', '배터리 최대치 100', '140', 'Q·R을 위한 저장 용량 증가'),
    CoreUpgrade(FOCUS, '집광', 'Q 사거리', '+25%', '멀리 있는 적을 먼저 제압'),
    CoreUpgrade(SPREAD, '확산', 'R 조명 범위', '+25%', '더 넓은 이동·방어 공간 확보'),
)
UPGRADE_KEYS = frozenset(upgrade.key for upgrade in CORE_UPGRADES)


@dataclass(frozen=True)
class SupplyOffer:
    slot: int
    description: tuple[str, str]
    cost: int = 20

    @property
    def name(self):
        return ITEM_NAMES[self.slot]


SUPPLY_OFFERS = (
    SupplyOffer(MEDKIT, ('체력 1칸 회복', '피격 후 회복'), 20),
    SupplyOffer(ATTACK_BOOST, ('8초 무기 ×1.5', '집중 공격 준비'), 30),
    SupplyOffer(LIGHT_BOMB, ('범위 피해 70', '적 공격 취소'), 25),
    SupplyOffer(SHIELD, ('6초 · 1회 차단', '위험 구간 대비'), 30),
)

SUPPLY_START = len(CORE_UPGRADES)
MAP_SELECTION = SUPPLY_START + len(SUPPLY_OFFERS)
DEPART_SELECTION = MAP_SELECTION + 1

# 다음 구역에서 준비가 유용한 상황을 설명한다. 구매 조건으로 쓰지 않는다.
STAGE_PREPARATIONS = {
    'hospital': ('좁은 병동 · 상층 교전', '비행형은 광륜으로, 귀환 전투는 광탄과 조명으로 대응하세요.'),
    'substation': ('갑각형 · 핵 수호자', '강공격과 후방 광륜, 보스실의 과부하·낙하 코일을 활용하세요.'),
}


class ManagementVisit:
    def __init__(self):
        self.chosen_upgrade = None
        self.notice = '강화는 전력 조각, 보급은 돈을 사용합니다. 구매 없이 출발할 수 있습니다.'

    @property
    def completed(self):
        return self.chosen_upgrade is not None

    def blocked_reason(self, player, selection):
        if selection not in range(len(CORE_UPGRADES)):
            return '선택할 수 없는 강화입니다'
        if self.completed:
            return '이번 방문의 강화를 완료했습니다'
        if CORE_UPGRADES[selection].key in player.core_upgrades:
            return '이미 적용한 강화입니다'
        if player.fragments < UPGRADE_COST:
            return '전력 조각이 부족합니다'
        return ''

    def purchase(self, player, selection):
        reason = self.blocked_reason(player, selection)
        if reason:
            self.notice = reason
            return False
        upgrade = CORE_UPGRADES[selection]
        if not player.apply_core_upgrade(upgrade.key):
            self.notice = '이미 적용한 강화입니다'
            return False
        player.fragments -= UPGRADE_COST
        self.chosen_upgrade = upgrade.key
        self.notice = f'{upgrade.name} 강화 완료 · 전력 조각 -2'
        return True

    def supply_blocked_reason(self, player, selection):
        if selection not in range(len(SUPPLY_OFFERS)):
            return '선택할 수 없는 보급품입니다'
        offer = SUPPLY_OFFERS[selection]
        if player.inventory.counts[offer.slot] >= STACK_LIMIT:
            return f'{offer.name} 보유 한도 {STACK_LIMIT}개에 도달했습니다'
        if player.money < offer.cost:
            return '돈이 부족합니다'
        return ''

    def purchase_supply(self, player, selection):
        reason = self.supply_blocked_reason(player, selection)
        if reason:
            self.notice = reason
            return False
        offer = SUPPLY_OFFERS[selection]
        if not player.inventory.add(offer.slot):
            self.notice = '보유 수량을 확인하세요'
            return False
        player.money -= offer.cost
        self.notice = f'{offer.name} +1 · {offer.cost}G 사용'
        return True
