import unittest
from unittest.mock import Mock, patch

from inventory import MEDKIT, ATTACK_BOOST, LIGHT_BOMB, SHIELD
from player import Player
from upgrades import ManagementVisit, SUPPLY_OFFERS


class SupplyPurchaseTests(unittest.TestCase):
    def setUp(self):
        loader = patch('pico2d.load_image', return_value=Mock())
        loader.start()
        self.addCleanup(loader.stop)
        self.player = Player(400, 96)
        self.player.fragments = 5
        self.player.money = 200
        self.visit = ManagementVisit()

    def test_supplies_can_be_bought_before_any_upgrade(self):
        for selection in (0, 2):
            self.assertTrue(self.visit.purchase_supply(self.player, selection))
        self.assertEqual((self.player.fragments, self.player.money), (5, 155))
        self.assertEqual(self.player.inventory.snapshot(), (1, 0, 1, 0))
        self.assertFalse(self.visit.completed)
        self.assertTrue(self.visit.purchase(self.player, 0))
        self.assertEqual((self.player.fragments, self.player.money), (3, 155))

    def test_four_supplies_use_quoted_money_only_without_consuming_or_using_items(self):
        self.visit.purchase(self.player, 1)
        self.player.health, self.player.battery = 1, 30
        self.player.inventory.select(3)
        for selection, slot in ((0, MEDKIT), (1, ATTACK_BOOST), (2, LIGHT_BOMB), (3, SHIELD)):
            self.assertTrue(self.visit.purchase_supply(self.player, selection))
            self.assertEqual(self.player.inventory.counts[slot], 1)
        self.assertEqual((self.player.fragments, self.player.money, self.player.health, self.player.battery), (3, 95, 1, 30))
        self.assertEqual(self.player.item_effects.attack_remaining, 0)
        self.assertEqual(self.player.item_effects.shield_remaining, 0)
        self.assertEqual(self.player.inventory.selected, 3)
        self.assertEqual(self.player.core_upgrades, {'focus'})

    def test_repeat_purchases_stop_at_per_type_limit_without_cost(self):
        self.visit.purchase(self.player, 0)
        for _ in range(2):
            self.assertTrue(self.visit.purchase_supply(self.player, 0))
        before = self.player.money
        self.assertFalse(self.visit.purchase_supply(self.player, 0))
        self.assertEqual((self.player.medkits, self.player.money, self.player.fragments), (2, before, 3))
        self.assertIn('한도', self.visit.notice)
        self.assertTrue(self.visit.purchase_supply(self.player, 1))

    def test_insufficient_and_invalid_selections_leave_currency_and_inventory_unchanged(self):
        self.visit.purchase(self.player, 2)
        self.player.fragments = 0
        self.player.money = 0
        for selection in (0, 1, 2, 3, -1, 4, 10):
            self.assertFalse(self.visit.purchase_supply(self.player, selection))
        self.assertEqual(self.player.fragments, 0)
        self.assertEqual(self.player.inventory.snapshot(), (0, 0, 0, 0))

    def test_fragments_cannot_replace_money_and_money_cannot_buy_upgrade(self):
        self.player.fragments = 99; self.player.money = 0
        self.assertFalse(self.visit.purchase_supply(self.player, 0))
        self.player.fragments = 0; self.player.money = 200
        self.assertFalse(self.visit.purchase(self.player, 0))
        self.assertTrue(self.visit.purchase_supply(self.player, 0))
        self.assertEqual((self.player.money, self.player.fragments), (180, 0))

    def test_exact_price_and_each_stack_limit_are_atomic(self):
        for i, offer in enumerate(SUPPLY_OFFERS):
            self.player.inventory.counts[offer.slot] = 0
            self.player.money = offer.cost
            self.assertTrue(self.visit.purchase_supply(self.player, i))
            self.assertEqual(self.player.money, 0)
            self.player.money = 999
            self.assertTrue(self.visit.purchase_supply(self.player, i))
            before = self.player.money
            self.assertFalse(self.visit.purchase_supply(self.player, i))
            self.assertEqual((self.player.inventory.counts[offer.slot], self.player.money), (2, before))


if __name__ == '__main__':
    unittest.main()
