import unittest
from unittest.mock import Mock,patch
from types import SimpleNamespace
from wraith import Wraith
from physics import Solid
from lighting import PortableLight,LightRegion


class WraithHitTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)
        self.w=Wraith(400,96,combat_bounds=(160,800))
        self.stage=SimpleNamespace(solids=[Solid(0,0,960,96)])
        self.p=SimpleNamespace(x=500,feet_y=96,motion=SimpleNamespace(on_ground=True))

    def test_ring_hit_aborts_dive_and_reels_before_returning_to_patrol(self):
        self.w.state='DIVE';self.w.dive_target=(500,106)
        self.w.receive_weapon(1,(400,200),'ring')
        self.assertEqual(self.w.health,65);self.assertIsNone(self.w.get_attack_box())
        self.assertIsNone(self.w.dive_target)
        start=(self.w.x,self.w.feet_y)
        for _ in range(30):self.w.update(1/120,self.p,self.stage)
        self.assertEqual((self.w.x,self.w.feet_y),start);self.assertEqual(self.w.state,'REEL')
        for _ in range(30):self.w.update(1/120,self.p,self.stage)
        self.assertEqual(self.w.state,'FLY_PATROL');self.assertGreater(self.w.dive_cooldown,0)

    def test_flash_stun_and_light_retreat_take_priority_over_ring_reel(self):
        self.w.receive_flash(1);duration=self.w.stun_remaining
        self.w.receive_weapon(1,(400,200),'ring');self.w.update(.1,self.p,self.stage)
        self.assertEqual(self.w.state,'STUNNED');self.assertLess(self.w.stun_remaining,duration)
        light=PortableLight(400,120,LightRegion(0,96,960,540),radius=200)
        self.w.update(.1,self.p,self.stage,light)
        self.assertEqual(self.w.state,'RETREAT');self.assertEqual(self.w.reel_remaining,0)

    def test_lethal_ring_and_reset_do_not_leave_reel_or_attack(self):
        self.w.health=35;self.w.state='DIVE';self.w.dive_target=(500,106)
        self.w.receive_weapon(1,(400,200),'ring');self.assertFalse(self.w.alive)
        self.w.update(1,self.p,self.stage);self.assertEqual(self.w.state,'DEAD')
        self.w.reset();self.assertEqual(self.w.state,'FLY_PATROL');self.assertEqual(self.w.reel_remaining,0)
