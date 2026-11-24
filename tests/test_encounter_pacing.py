import unittest
from unittest.mock import Mock,patch
from residential import ResidentialStage
from substation import SubstationStage
from physics import Motion
from player import Player
from wraith import Wraith


class EncounterPacingTests(unittest.TestCase):
    def test_roof_cover_can_be_crossed_by_basic_jump_and_supply_is_beyond_it(self):
        s=ResidentialStage();m=Motion(s.roof_cover.left-24,288)
        self.assertTrue(m.jump())
        for _ in range(120):m.step(1/120,1 if m.x<s.roof_cover.right+28 else 0,s.solids,s.width)
        self.assertEqual(m.feet_y,288);self.assertGreater(m.x,s.roof_cover.right)
        box=next(b for b in s.supply_boxes if b.identity=='rooftop-light-bomb')
        self.assertGreater(box.x,s.roof_cover.right);self.assertEqual(box.feet_y,288)

    @patch('pico2d.load_image',return_value=Mock())
    def test_roof_wraith_keeps_target_fixed_and_recovers_low_after_dodge(self,_):
        s=ResidentialStage();p=Player(1632,288)
        e=next(e for e in s.enemy_placements if e.kind=='wraith')
        w=Wraith(e.x,e.feet_y,combat_bounds=e.bounds);w.dive_cooldown=0
        w.update(0,p,s);self.assertEqual(w.state,'DIVE_WINDUP')
        target=w.dive_target;p.x=1700
        for _ in range(110):w.update(1/120,p,s)
        self.assertEqual(w.dive_target,target)
        for _ in range(65):w.update(1/120,p,s)
        self.assertEqual(w.state,'RECOVER')
        self.assertLess(w.feet_y,360)
        self.assertGreater(w.state_time,0)

    def test_substation_supporters_stay_behind_front_guard_and_away_from_other_encounters(self):
        s=SubstationStage();e=s.enemy_placements
        for front,support in ((0,1),(2,3),(5,6)):
            self.assertLess(e[front].x,e[support].x)
            self.assertGreaterEqual(e[support].bounds[0],e[front].x)
            self.assertEqual(e[front].feet_y,e[support].feet_y)
        self.assertEqual(len(e),10)
        self.assertEqual(s.guard_groups['upper'],('substation-shade-7',))
