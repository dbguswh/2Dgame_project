import unittest
from unittest.mock import Mock,patch
from session import GameSession
from substation import PowerFacilityStage as SubstationStage
# 공유 설비/핵 판정의 단위 검사. 실제 분리 구역은 test_tower_discovery에서 검증.
from guardian_wave import GroundWave
from physics import Solid,Motion
from lighting import PortableLight,LightRegion
from world import update_world,restore_enemies


class GuardianTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)
        self.g=GameSession(SubstationStage);self.g.start_game()
        self.p,self.s=self.g.player,self.g.stage;self.b=self.g.enemies[8]

    def begin(self):
        self.b.reset()
        self.s.breakers=[True,True];self.p.x=3240;self.p.feet_y=96;self.p.motion.on_ground=True
        self.s.before_update(self.p);self.s.update(1.1);self.b.update(0,self.p,self.s)

    def tick_boss(self,seconds):
        for _ in range(round(seconds*120)):self.b.update(1/120,self.p,self.s,self.p.light)

    def test_dormant_guard_cannot_be_damaged_before_entry_or_during_intro(self):
        for attack in (lambda:self.b.receive_weapon(1,(3504,140),'breaker'),lambda:self.b.receive_flash(1),lambda:self.b.receive_bomb(1)):
            self.assertFalse(attack());self.assertEqual(self.b.health,280)
        self.s.breakers=[True,True];self.p.x=3240;self.s.before_update(self.p);self.s.update(.5)
        self.b.update(0,self.p,self.s);self.assertFalse(self.b.receive_flash(1))

    def test_entry_needs_both_breakers_and_ground_and_waits_before_combat(self):
        self.p.x=3240;self.s.before_update(self.p);self.assertFalse(self.s.boss_started)
        self.s.breakers=[True,True];self.p.motion.on_ground=False
        self.s.before_update(self.p);self.assertFalse(self.s.boss_started)
        self.p.motion.on_ground=True;self.s.before_update(self.p)
        self.assertTrue(self.s.controls_locked);self.assertEqual(self.p.checkpoint_position,(3040,192))
        self.s.update(1.1);self.assertTrue(self.s.boss_active);self.assertFalse(self.s.controls_locked)
        self.assertFalse(self.s.arena_gate.is_open)

    def test_closed_arena_blocks_retreat_and_fixed_camera_shows_whole_room(self):
        self.begin();m=Motion(3232,96)
        for _ in range(120):m.step(1/120,-1,self.s.solids,self.s.width)
        self.assertGreaterEqual(m.x,self.s.arena_gate.solid.right+12-1e-8)
        self.assertEqual(self.s.camera_position(self.p,2760),2880)

    def test_slam_locks_direction_has_one_hit_and_opens_recovery(self):
        self.begin();self.p.x=3420;self.b.motion.x=3504;self.b.face_dir=-1
        self.b._enter('SLAM_WINDUP');self.p.x=3600;self.tick_boss(.85)
        self.assertEqual(self.b.face_dir,-1);self.assertEqual(self.b.state,'BOSS_SLAM')
        self.assertIsNotNone(self.b.get_attack_box());self.b.mark_attack_contact()
        self.assertIsNone(self.b.get_attack_box());self.tick_boss(.25)
        self.assertEqual(self.b.state,'RECOVER');self.assertFalse(self.b.guarding)

    def test_half_health_transitions_once_then_emits_two_waves(self):
        self.begin();self.b.health=140;self.b.update(0,self.p,self.s)
        self.assertEqual(self.b.state,'PHASE_SHIFT');self.tick_boss(.75)
        self.assertEqual(self.b.state,'RECOVER');self.assertTrue(self.b.phase_shown)
        self.b._enter('WAVE_WINDUP');self.tick_boss(.81)
        self.assertEqual(len(self.b.bolts),1);self.tick_boss(.45)
        self.assertEqual(len(self.b.bolts),2);self.assertEqual(self.b.bolts[0].speed,280)

    def test_flash_or_breaker_cancels_second_wave_and_opens_armor(self):
        for attack in ('flash','breaker','bomb'):
            self.begin();self.b.health=140;self.b.phase_shown=True;self.b.bolts=[]
            self.b._enter('WAVE_WINDUP');self.tick_boss(.81)
            self.assertEqual(len(self.b.bolts),1)
            if attack=='flash':self.b.receive_flash(1)
            elif attack=='bomb':self.b.receive_bomb(1)
            else:self.b.receive_weapon(1,(3504,150),'breaker')
            self.tick_boss(.6);self.assertEqual(len(self.b.bolts),1)
            self.assertFalse(self.b.guarding)

    def test_boss_retreats_outside_upgraded_light_without_attacking_inside(self):
        self.begin();self.b.motion.x=3504
        light=PortableLight(3504,120,LightRegion(2880,96,3840,540),radius=200)
        self.b._enter('WAVE_WINDUP')
        for _ in range(600):
            self.b.update(1/120,self.p,self.s,light)
            if light.illuminates(self.b.get_bb()):self.assertIsNone(self.b.consume_attack())
        self.assertFalse(light.illuminates(self.b.get_bb()));self.assertFalse(self.b.extra_wave)

    def test_death_resets_living_boss_but_preserves_breakers_and_resources(self):
        self.begin();self.b.receive_weapon(1,(3504,150),'breaker');self.p.battery=9
        self.g.records.remember(self.p,self.s);self.g.records.restore_after_death(self.p,self.s)
        restore_enemies(self.g.enemies,self.s)
        self.assertEqual(self.b.health,280);self.assertFalse(self.b.awake or self.s.boss_started)
        self.assertEqual((self.p.x,self.p.feet_y),(3040,192))
        self.assertEqual(self.p.battery,9);self.assertTrue(self.s.both_breakers and self.s.arena_gate.is_open)

    def test_victory_exposes_core_and_never_respawns_boss_after_death(self):
        self.begin();self.b.take_damage(amount=280);self.s.update_combat_seals(self.g.enemies)
        self.s.update(.6);self.assertEqual(self.s.core_state,'EXPOSED');self.assertTrue(self.s.arena_gate.is_open)
        self.g.records.remember(self.p,self.s);self.g.records.restore_after_death(self.p,self.s)
        restore_enemies(self.g.enemies,self.s)
        self.assertFalse(self.b.alive);self.assertEqual(self.b.state,'DEAD')
        self.assertTrue(self.s.is_respawn_sealed(self.s.respawns.points[8]))
        self.g.restart_stage();self.assertFalse(self.s.guard_complete('core'));self.assertEqual(self.b.health,280)

    def test_ground_wave_hits_once_and_jump_clears_it(self):
        for height,hit in ((96,True),(140,False)):
            self.p.x=3400;self.p.feet_y=height
            wave=GroundWave(3300,96,1);wave.update(.6,self.s.base_solids,self.p)
            self.assertEqual(wave.consume_hit(),hit);self.assertFalse(wave.consume_hit())

    def test_wave_is_blocked_by_wall_light_and_fixed_power(self):
        self.p.x=3600;self.p.feet_y=96
        for wall,light,fixed in (([Solid(3370,96,3390,200)],None,None),
                                 ([],PortableLight(3400,120,LightRegion(2880,96,3840,540)),None),
                                 ([],None,lambda box:True)):
            wave=GroundWave(3300,96,1);wave.update(1,wall,self.p,light,fixed)
            self.assertFalse(wave.active);self.assertFalse(wave.consume_hit())

    def test_zero_battery_can_break_armor_and_core_reserve_supplies_one_halo(self):
        self.begin();self.p.battery=0
        self.assertTrue(self.b.receive_weapon(1,(3504,150),'breaker'));self.assertEqual(self.b.health,210)
        self.b.take_damage(amount=210);self.s.update_combat_seals(self.g.enemies)
        self.s.emergency_charge(self.p);self.assertEqual(self.p.battery,10)

    def test_boss_visibility_never_becomes_a_combat_light(self):
        from visibility import build_field
        self.begin();self.s.update_combat_seals(self.g.enemies)
        field=build_field(self.s,self.p,2880)
        self.assertLess(field.sample(self.b.x-2880,180),180)
        self.assertFalse(self.s.is_temporarily_lit(self.b.get_bb()))

    def test_pause_and_focus_loss_freeze_intro_attack_and_wave(self):
        self.begin();self.b._enter('WAVE_WINDUP')
        before=self.b.state_time,self.s.boss_intro
        self.g.state='PAUSED';self.g.update(2)
        self.assertEqual((self.b.state_time,self.s.boss_intro),before)
        self.g.state='PLAY';self.g.update(2,focused=False)
        self.assertEqual((self.b.state_time,self.s.boss_intro),before)
