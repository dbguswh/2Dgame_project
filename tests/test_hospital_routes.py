"""상층 탐색에 필요한 바닥·조명 이탈·부활 동선의 회귀 검사."""
import unittest
from unittest.mock import Mock,patch
from hospital import HospitalStage
from enemy_factory import create_enemy
from lighting import PortableLight
from player import Player


class HospitalRouteTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock())
        loader.start();self.addCleanup(loader.stop)
        self.stage=HospitalStage()
        self.player=Player(*self.stage.start)

    def test_all_interactable_goals_and_checkpoint_feet_have_real_support(self):
        s=self.stage
        targets=[(x,y-16) for x,y in s.part_positions.values()]
        targets+=list(s.return_checkpoints.values())
        targets+=[(b.x,b.feet_y) for b in s.supply_boxes]
        targets+=[(s.fragment_cache.x,s.fragment_cache.feet_y)]
        for x,y in targets:
            self.assertTrue(any(f.left+12<=x<=f.right-12 and f.top==y for f in s.base_solids),(x,y))

    def test_upper_guards_escape_upgraded_light_without_leaving_platforms(self):
        s=self.stage
        for index,x,y in ((0,384,288),(6,2640,288)):
            with self.subTest(guard=index):
                enemy=create_enemy(s.enemy_placements[index])
                light=PortableLight(x,y+24,s.light_regions[0 if index==0 else 4],radius=200)
                for _ in range(600):enemy.update(1/120,self.player,s,light)
                self.assertFalse(light.illuminates(enemy.get_bb()),(enemy.state,enemy.x,enemy.feet_y))
                self.assertNotEqual(enemy.state,'LIGHT_WAIT')
                self.assertGreaterEqual(enemy.feet_y,96)

    def test_ground_guards_use_jumpable_cover_when_light_blocks_the_entry(self):
        s=self.stage
        for index,x in ((8,1000),(5,2048),(1,304),(10,576)):
            with self.subTest(guard=index):
                enemy=create_enemy(s.enemy_placements[index])
                light=PortableLight(x,120,s.light_regions[0 if index==8 else 4],radius=200)
                for _ in range(600):enemy.update(1/120,self.player,s,light)
                self.assertFalse(light.illuminates(enemy.get_bb()),(enemy.state,enemy.x,enemy.feet_y))
                self.assertNotEqual(enemy.state,'LIGHT_WAIT')

    def test_each_branch_has_one_return_spawn_and_a_includes_ward_guard(self):
        s=self.stage
        for key in ('A','B'):
            points=s.corridor_points(key)
            self.assertEqual(len(points),1)
            index=1 if key=='A' else 3
            corridor=s.light_regions[index]
            self.assertTrue(corridor.left<points[0].x<corridor.right)
        for region in (s.light_regions[0],s.light_regions[4]):
            room=[e for e in s.enemy_placements if region.left<e.x<region.right]
            self.assertEqual(len(room),5 if region is s.light_regions[0] else 4)
            self.assertEqual(sum(e.kind=='wraith' for e in room),1)

    def test_flyers_cancel_attack_and_reach_dark_air_above_deployed_light(self):
        s=self.stage
        for index,region in ((3,s.light_regions[0]),(7,s.light_regions[4])):
            with self.subTest(flyer=index):
                enemy=create_enemy(s.enemy_placements[index])
                light=PortableLight(enemy.x,120,region,radius=200)
                for _ in range(600):enemy.update(1/120,self.player,s,light)
                self.assertFalse(light.illuminates(enemy.get_bb()))
                self.assertIsNone(enemy.get_attack_box())
                self.assertLessEqual(enemy.feet_y+48,540)
