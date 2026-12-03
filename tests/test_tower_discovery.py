import unittest
from unittest.mock import Mock,patch
import pico2d
from session import GameSession
from residential import ResidentialStage
from hospital import HospitalStage
from substation import SubstationStage
from tower import TowerStage
from progress import ProgressRecords
from inventory import ATTACK_BOOST
from discovery_doors import DOORS,nearby_room
from side_rooms import CONTROL_ARCHIVE_X, CONTROL_RELAY_X, ROOM_ENTER_TIME


def tap(g,key):
    for kind in (pico2d.SDL_KEYDOWN,pico2d.SDL_KEYUP):
        event=pico2d.Event(kind);event.key=key;g.handle_event(event)


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)
        self.g=GameSession();self.g.start_game();self.p=self.g.player

    def enter(self,factory=ResidentialStage):
        if factory is not ResidentialStage:
            self.g.stage_factory=factory;self.g.start_game();self.p=self.g.player
        s=self.g.stage
        if s.stage_id=='hospital':s.parts['B']=True
        self.p.x,self.p.feet_y=DOORS[s.stage_id][1:]
        self.p.motion.on_ground=True;tap(self.g,pico2d.SDLK_e);self.g.update(0)
        self.g.update(ROOM_ENTER_TIME)
        self.assertEqual(self.g.state,'ROOM')
        return self.g.side_room

    def leave(self):
        self.p.x,self.p.feet_y=112,96;self.p.motion.on_ground=True
        tap(self.g,pico2d.SDLK_e);self.g.update(0)

    def talk(self,x=776):
        self.p.x,self.p.feet_y=x,96;self.p.motion.on_ground=True
        tap(self.g,pico2d.SDLK_e);self.g.update(0)

    def test_room_requires_ground_close_range_and_hospital_b_part(self):
        p=self.p;s=self.g.stage;_,door_x,door_y=DOORS[s.stage_id];p.x,p.feet_y=door_x,door_y
        p.motion.on_ground=False;self.assertIsNone(nearby_room(s,p))
        p.motion.on_ground=True;p.x=door_x+37;self.assertIsNone(nearby_room(s,p))
        p.x=door_x;self.assertEqual(nearby_room(s,p),'workshop')
        s=HospitalStage();p.x=2080
        self.assertIsNone(nearby_room(s,p));s.parts['B']=True
        self.assertEqual(nearby_room(s,p),'control')

    def test_room_preserves_main_world_actors_and_position_on_return(self):
        room=self.enter();s=self.g.stage;actors=self.g.enemies
        state=s.capture_state();locations=[e.x for e in actors]
        self.g.update(2)
        self.assertEqual(s.capture_state(),state);self.assertEqual([e.x for e in actors],locations)
        self.leave()
        self.assertEqual(self.g.state,'PLAY');self.assertIs(self.g.enemies,actors)
        self.assertEqual((self.p.x,self.p.feet_y),DOORS[s.stage_id][1:])
        self.assertIs(self.g.stage,s)

    def prepare_workshop(self):
        self.enter();r=self.g.side_room
        self.p.story_records.update(('mechanic_story','carbine_examined'))
        self.talk();return r

    def test_workshop_restores_weapon_once_and_keeps_buff_at_eight_seconds(self):
        self.p.money=40;self.p.item_effects.activate(ATTACK_BOOST)
        r=self.prepare_workshop()
        remaining=self.p.item_effects.attack_remaining
        tap(self.g,pico2d.SDLK_e);self.g.update(0)
        self.assertEqual((self.p.money,self.p.carbine_unlocked),(0,True))
        self.assertEqual(self.p.item_effects.attack_remaining,remaining)
        tap(self.g,pico2d.SDLK_e);self.assertEqual(self.p.money,0)
        self.assertEqual(self.p.weapon,'carbine');self.assertFalse(r.purchase(self.p))
        self.g.update(0);self.leave()
        self.p.item_effects.clear();self.p.add_item(ATTACK_BOOST)
        self.assertTrue(self.p.use_selected_item(ATTACK_BOOST))
        self.assertEqual((self.p.item_effects.attack_remaining,self.p.item_effects.boost_duration),(8,8))
        self.g.records.restore_after_death(self.p,self.g.stage)
        self.assertTrue(self.p.carbine_unlocked);self.assertEqual(self.p.money,0)
        self.g.restart_stage();self.assertFalse(self.p.carbine_unlocked);self.assertEqual(self.p.money,0)

    def test_insufficient_money_leaves_flags_stock_and_money_unchanged(self):
        self.p.money=39;self.prepare_workshop()
        before=self.p.inventory.snapshot();tap(self.g,pico2d.SDLK_e)
        self.assertEqual((self.p.money,self.p.carbine_unlocked,self.p.inventory.snapshot()),(39,False,before))
        self.assertIn('부족',self.g.side_room.notice)

    def test_pause_dialogue_and_focus_freeze_and_combat_items_are_blocked(self):
        self.p.add_item(ATTACK_BOOST);self.p.item_effects.attack_remaining=5
        self.enter();self.g.update(.5);self.assertEqual(self.p.item_effects.attack_remaining,4.5)
        for key in (pico2d.SDLK_f,pico2d.SDLK_q,pico2d.SDLK_r,pico2d.SDLK_w):tap(self.g,key)
        self.g.update(0);self.assertEqual((self.p.battery,self.p.inventory.counts[1]),(100,1))
        tap(self.g,pico2d.SDLK_ESCAPE);self.g.update(2)
        self.assertEqual((self.g.state,self.p.item_effects.attack_remaining),('PAUSED',4.5))
        tap(self.g,pico2d.SDLK_ESCAPE);self.assertEqual(self.g.state,'ROOM')
        self.g.update(2,focused=False);self.assertEqual(self.p.item_effects.attack_remaining,4.5)
        self.talk();clock=self.g.play_time;self.g.update(2)
        self.assertEqual(self.p.item_effects.attack_remaining,4.5)
        self.assertEqual(self.g.play_time,clock)

    def test_control_repair_pause_return_and_stage_restart(self):
        self.enter(HospitalStage);self.talk(CONTROL_ARCHIVE_X);room=self.g.side_room
        tap(self.g,pico2d.SDLK_e);tap(self.g,pico2d.SDLK_e)
        self.talk(CONTROL_RELAY_X)
        self.g.update(.5);self.assertFalse(self.p.tower_support_link)
        tap(self.g,pico2d.SDLK_ESCAPE);self.g.update(3);self.assertEqual(room.repair_elapsed,.5)
        tap(self.g,pico2d.SDLK_ESCAPE);self.g.update(.6)
        self.assertTrue(self.p.tower_support_link)
        self.leave();self.assertTrue(self.g.records.latest.tower_support_link)
        self.assertTrue(self.g.stage.parts['B'])
        self.g.records.restore_after_death(self.p,self.g.stage);self.assertTrue(self.p.tower_support_link)
        self.g.restart_stage();self.assertFalse(self.p.tower_support_link)

    def test_restart_inside_room_returns_to_main_stage_entry(self):
        self.enter();self.g.restart_stage()
        self.assertIsNone(self.g.side_room);self.assertEqual(self.g.state,'PLAY')
        self.assertEqual((self.p.x,self.p.feet_y),self.g.stage.start)

    def test_hospital_return_stairs_reach_control_door_at_ground_level(self):
        from physics import Motion
        s=HospitalStage();s.installed['A']=True;s.parts['B']=True;s.update(.6)
        m=Motion(2608,288)
        for _ in range(720):m.step(1/120,-1 if m.x>2080 else 0,s.solids,s.width)
        self.assertAlmostEqual(m.feet_y,96)
        self.assertLess(abs(m.x-2080),2)

    def test_workshop_alley_is_accessible_without_speed_or_extra_jump(self):
        from physics import Motion
        s=ResidentialStage();m=Motion(1280,96)
        _,door_x,door_y=DOORS[s.stage_id]
        for _ in range(600):m.step(1/120,1 if m.x<door_x else 0,s.solids,s.width)
        self.assertEqual(m.feet_y,door_y);self.assertLess(abs(m.x-door_x),2)

    def test_workshop_entrance_is_clear_of_ledges_and_medkit_interaction(self):
        stage=self.g.stage
        _,x,y=DOORS[stage.stage_id]
        for ledge in (*stage.lower_walkways,*stage.supply_ledges,*stage.upper_walkways):
            self.assertFalse(ledge.left<x+61 and ledge.right>x-61 and ledge.bottom<y+165 and ledge.top>y)
        supply=next(box for box in stage.supply_boxes if box.identity=='workshop-medkit')
        self.assertGreater(abs(supply.x-x),48+36)
        self.p.x,self.p.feet_y=supply.x,y
        self.assertIsNone(nearby_room(stage,self.p))
        self.assertIs(stage.nearby_supply(self.p),supply)


class TowerSplitTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)

    def test_real_stage_compositions_and_no_unused_left_room(self):
        s=SubstationStage();t=TowerStage()
        self.assertEqual(len(s.enemy_placements),9)
        self.assertFalse(any(e.kind=='guardian' for e in s.enemy_placements))
        self.assertEqual([e.kind for e in t.enemy_placements],['guardian'])
        from physics import Motion
        m=Motion(*t.start)
        for _ in range(200):m.step(1/60,-1,t.solids,t.width)
        self.assertGreaterEqual(m.x,2892)

    def test_two_breakers_required_then_ascent_preserves_resources_and_flags(self):
        g=GameSession(SubstationStage);g.start_game();p,s=g.player,g.stage
        p.x,p.feet_y=s.tower_lift_position;p.motion.on_ground=True
        tap(g,pico2d.SDLK_e);g.update(0);self.assertEqual(g.state,'PLAY')
        s.breakers=[True,True];s.update(.6);p.health,p.battery=2,17
        p.money=51;p.carbine_unlocked=True;p.tower_support_link=True
        tap(g,pico2d.SDLK_e);g.update(0);self.assertEqual(g.state,'TRANSITION')
        g.update(1);elapsed=g.transition_elapsed;g.update(5,focused=False)
        self.assertEqual(g.transition_elapsed,elapsed)
        g.update(1.8);self.assertIsInstance(g.stage,TowerStage)
        self.assertEqual((g.state,p.health,p.battery,p.money),('PLAY',2,17,51))
        self.assertTrue(g.records.entry.carbine_unlocked and g.records.entry.tower_support_link)
        self.assertEqual([e.kind for e in g.enemies],['guardian'])
        g.restart_stage();self.assertIsInstance(g.stage,TowerStage);self.assertEqual(p.battery,17)

    def test_defense_wall_requires_discovery_and_blocks_waves_once_per_attempt(self):
        from guardian_wave import GroundWave
        from tower import DEFENSE_RISE, DEFENSE_HOLD, DEFENSE_SOLID, DEFENSE_X
        g=GameSession(TowerStage);g.start_game();p,s=g.player,g.stage
        p.x,p.feet_y=s.support_position;p.motion.on_ground=True
        p.tower_support_link=True;s.interact(p);self.assertFalse(s.support_used)
        s.boss_started=True;s.boss_intro=1.1
        p.tower_support_link=False;s.interact(p);self.assertFalse(s.support_used)
        p.tower_support_link=True;p.battery=0
        tap(g,pico2d.SDLK_e);g.update(0)
        self.assertTrue(s.support_used)
        self.assertEqual(s.defense_remaining,0)
        self.assertEqual(p.battery,0)
        g.update(DEFENSE_RISE)
        self.assertAlmostEqual(s.defense_remaining,DEFENSE_HOLD)
        self.assertNotIn(DEFENSE_SOLID,s.solids)
        for _ in range(2):
            wave=GroundWave(DEFENSE_X+47,96,-1)
            g.enemies[0].bolts.append(wave)
            g.update(.45)
            self.assertFalse(wave.active)
            self.assertIs(wave.blocked_by,DEFENSE_SOLID)
            self.assertEqual(p.health,3)
            self.assertGreater(wave.x,DEFENSE_X)
        g.update(DEFENSE_HOLD)
        self.assertEqual(s.defense_remaining,0)
        s.interact(p);self.assertIsNone(s.support_elapsed)
        g.records.remember(p,s);g.records.restore_after_death(p,s)
        self.assertFalse(s.support_used)
        self.assertTrue(p.tower_support_link)

    def test_tower_defeat_checkpoint_and_preparation_charger(self):
        g=GameSession(TowerStage);g.start_game();p,s=g.player,g.stage
        p.x,p.feet_y=3240,96;p.motion.on_ground=True;s.before_update(p)
        self.assertEqual(p.checkpoint_position,(3032,96))
        g.records.remember(p,s);g.records.restore_after_death(p,s)
        self.assertEqual((p.x,p.feet_y),(3032,96))
        p.battery=0;s.interact(p);self.assertEqual(p.battery,100)

    def test_only_tower_completion_starts_city_restoration(self):
        g=GameSession(TowerStage);g.start_game();g.stage.completed=True;g.update(0)
        self.assertEqual(g.state,'ENDING');self.assertIsNotNone(g.ending)

    def test_actual_substation_upper_route_lands_at_tower_lift(self):
        from physics import Motion
        s=SubstationStage();s.breakers=[True,True];s.update(.6);m=Motion(2816,288)
        for _ in range(600):m.step(1/120,1 if m.x<3120 else 0,s.solids,s.width)
        self.assertEqual(m.feet_y,144);self.assertLess(abs(m.x-3120),2)

    def test_missed_seal_cut_can_return_to_preparation_charger_after_victory(self):
        from physics import Motion
        g=GameSession(TowerStage);g.start_game();p,s=g.player,g.stage;b=g.enemies[0]
        b.awake=True;b.take_damage(amount=999);s.update_combat_seals(g.enemies)
        s.boss_started=True;s.arena_gate.progress=0;s.emergency_used=True;s.update(.6)
        p.battery=0
        self.assertEqual(s.navigation_target(p)[:2],s.charger_position)
        m=Motion(3496,96)
        for _ in range(600):m.step(1/120,-1 if m.x>3032 else 0,s.solids,s.width)
        self.assertEqual(m.feet_y,96);self.assertLess(abs(m.x-3032),2)
        p.x,p.feet_y=s.charger_position;p.motion.on_ground=True
        self.assertTrue(s.interact(p));self.assertEqual(p.battery,p.max_battery)
