import unittest
from unittest.mock import Mock, patch

import pico2d

from inventory import LIGHT_BOMB, MEDKIT, SHIELD, ATTACK_BOOST
from residential import ResidentialStage
from session import GameSession


class SupplyLayoutTests(unittest.TestCase):
    def setUp(self):
        loader = patch('pico2d.load_image', return_value=Mock())
        loader.start()
        self.addCleanup(loader.stop)
        self.game = GameSession()
        self.game.start_game()
        self.game.enemies = []
        self.stage, self.player = self.game.stage, self.game.player

    def press_e(self):
        for event_type in (pico2d.SDL_KEYDOWN, pico2d.SDL_KEYUP):
            event = pico2d.Event(event_type)
            event.key = pico2d.SDLK_e
            self.game.handle_event(event)
        self.game.update(0)

    def test_no_free_entrance_supplies_and_first_heal_follows_ground_encounter(self):
        medkit = self.stage.supply_boxes[0]
        speed = next(b for b in self.stage.supply_boxes if b.item == ATTACK_BOOST)
        crate = next(s for s in self.stage.solids if s.bottom == 96 and not s.one_way)
        self.assertFalse(any(b.x < self.stage.enemy_placements[0].bounds[0]
                             for b in self.stage.supply_boxes))
        self.assertGreater(medkit.x, self.stage.enemy_placements[0].bounds[1])
        self.assertGreater(speed.x, self.stage.approach_ledges[0].right)
        self.assertGreater(speed.feet_y, 96)
        self.assertEqual(sum(b.feet_y==96 for b in self.stage.supply_boxes),1)
        self.assertGreaterEqual(self.stage.enemy_placements[0].bounds[0], crate.right)

    def test_every_supply_has_room_for_box_lid_and_loot_on_same_support(self):
        for box in self.stage.supply_boxes:
            with self.subTest(box=box.identity):
                self.assertTrue(any(s.top == box.feet_y and s.left <= box.x - 34
                                    and s.right >= box.x + 34 for s in self.stage.solids))
                x, y = box.pickup_position
                self.assertGreater(y, box.feet_y)
                self.assertLess(abs(x - box.x), 34)

    def test_heal_on_first_landing_then_bomb_and_later_connector_shield(self):
        shield = next(b for b in self.stage.supply_boxes if b.item == SHIELD)
        bomb = next(b for b in self.stage.supply_boxes if b.item == LIGHT_BOMB)
        first = self.stage.approach_ledges[0]
        self.assertGreaterEqual(first.right - first.left, 128)
        medkit = self.stage.supply_boxes[0]
        self.assertEqual(medkit.feet_y, first.top)
        self.assertGreaterEqual(medkit.x - first.left, 48)
        self.assertGreaterEqual(first.right - medkit.x, 48)
        self.assertGreater(shield.x, self.stage.enemy_placements[4].bounds[1])
        self.assertLess(shield.x, self.stage.enemy_placements[5].bounds[0])
        self.assertEqual(shield.feet_y, self.stage.workshop_ledges[0].top)
        self.assertEqual(bomb.feet_y, self.stage.UPPER_FLOOR_Y)
        # 복구 설비 앞의 공짜 보급 대신 옥상 교전 중 선택하는 소모품이다.
        bounds=self.stage.enemy_placements[2].bounds
        self.assertTrue(bounds[0] < bomb.x < bounds[1])
        self.assertGreater(bomb.x-self.stage.fixture_position[0],128)

    def test_workshop_reward_stations_are_separated_and_supported(self):
        medkit = self.stage.supply_boxes[1]
        battery, fuse = self.stage.return_battery_position, self.stage.fuse_position
        self.assertEqual(medkit.item, MEDKIT)
        self.assertGreaterEqual(battery[0] - medkit.x, 64)
        self.assertGreaterEqual(fuse[0] - battery[0], 64)
        self.assertEqual(medkit.feet_y,96)
        for x,y in (battery,fuse):
            self.assertTrue(any(s.top == y-16 and s.left <= x - 24
                                and s.right >= x + 24 for s in self.stage.solids))

    def test_e_opens_closer_box_without_installing_carried_fuse(self):
        self.stage.fuse_state = 'CARRIED'
        box = self.stage.supply_boxes[2]
        self.player.x, self.player.feet_y = box.x - 24, box.feet_y
        self.assertIn('광탄', self.stage.interaction_prompt(self.player)[2])
        self.press_e()
        self.assertTrue(box.opened)
        self.assertEqual(self.stage.fuse_state, 'CARRIED')
        self.assertFalse(self.stage.fixture_powered)

    def test_e_installs_fuse_when_console_is_closer_than_box(self):
        self.stage.fuse_state = 'CARRIED'
        x, y = self.stage.fixture_position
        self.player.x, self.player.feet_y = x + 24, y
        self.assertIn('퓨즈 설치', self.stage.interaction_prompt(self.player)[2])
        self.press_e()
        self.assertTrue(self.stage.fixture_powered)
        self.assertFalse(self.stage.supply_boxes[2].opened)

    def test_opened_box_does_not_keep_stealing_e_or_hide_console_prompt(self):
        box = self.stage.supply_boxes[2]
        box.open()
        self.stage.fuse_state = 'CARRIED'
        self.player.x, self.player.feet_y = self.stage.fixture_position
        self.assertIsNone(self.stage.nearby_supply(self.player))
        self.assertIn('퓨즈 설치', self.stage.interaction_prompt(self.player)[2])
        self.press_e()
        self.assertTrue(self.stage.fixture_powered)

    def test_enlarged_drops_can_be_touched_beside_box_in_each_stage(self):
        from hospital import HospitalStage
        from substation import SubstationStage
        for factory in (ResidentialStage,HospitalStage,SubstationStage):
            with self.subTest(stage=factory.__name__):
                game=GameSession(factory);game.start_game();game.enemies=[]
                box=game.stage.supply_boxes[0];box.open();box.update(.3)
                player=game.player;player.medkits=0;player.motion.on_ground=True
                player.x,player.feet_y=box.x+80,box.feet_y
                game.update(0);self.assertFalse(box.claimed)
                player.x=box.x+48;game.update(0)
                self.assertTrue(box.claimed);self.assertEqual(player.medkits,1)
                game.update(0);self.assertEqual(player.medkits,1)


if __name__ == '__main__':
    unittest.main()
