"""실제 플레이 상태의 변화에만 효과음을 연결한다."""

from tower import DEFENSE_X
from guardian_finish import BREAK_AT, KNEEL_AT
from restoration_ending import CORE_POWER_LINK_AT
from inventory import ATTACK_BOOST, LIGHT_BOMB, MEDKIT, SHIELD


MENUS = {'TITLE','PAUSED','CITY_MAP','MANAGEMENT','STAGE_CLEAR','SETTINGS','HELP'}
ATTACKS = {
    'air':'blade_air', 'upper':'blade_upper', 'dash':'blade_dash', 'heavy':'blade_heavy',
    'flash':'flash','carbine':'carbine','bomb':'bomb_throw',
}
HIT_CUES = {'ring':'ring_hit', 'carbine':'carbine_hit', 'flash':'flash_hit', 'bomb':None}
PICKUP_CUES = {
    MEDKIT: 'pickup_medkit', ATTACK_BOOST: 'pickup_boost', LIGHT_BOMB: 'pickup_bomb',
    SHIELD: 'pickup_shield',
}
ENEMY_ACTIONS = {
    'WINDUP':'shade_warn','LUNGE_WINDUP':'shade_lunge_warn','RANGED_WINDUP':'shade_shot_warn',
    'DIVE_WINDUP':'wraith_warn','DIVE':'wraith_dive','LUNGE':'shade_attack',
    'STRIKE':'shade_attack','PHASE_SHIFT':'boss_phase','SLAM_WINDUP':'slam_warn',
    'BACKFLOW':'boss_phase','BOSS_SLAM':'slam','WAVE_WINDUP':'wave_warn',
    'RUSH_WINDUP':'shade_lunge_warn','BOSS_RUSH':'brute_attack',
    'LEAP_WINDUP':'brute_warn','BOSS_LEAP':'wraith_dive','LEAP_IMPACT':'slam',
}


class AudioEvents:
    def __init__(self, play):
        self.play = play
        self.stage = None
        self.player = None
        self.room = None
        self.state = None
        self.from_guide = False
        self.previous = {}
        self.current = {}
        self.stride = 0.
        self.next_step = 12
        self.audible = True

    def prior(self, key, value):
        self.current[key] = value
        return self.previous.get(key,value)

    def cue(self, name, x=None, y=None):
        if self.audible:
            distance = x-self.player.x if x is not None else 0.
            height = y-self.player.feet_y if y is not None else 0.
            self.play(name,distance,height)

    def rise(self, key, active, cue, x=None, y=None):
        previous = self.prior(key,active)
        if active and not previous:
            self.cue(cue,x,y)

    def sync(self, game):
        old_stage, old_player, old_room = self.stage, self.player, self.room
        old_state = self.state
        self.stage, self.player, self.room, self.state = game.stage, game.player, game.side_room, game.state
        self.previous, self.current = self.current, {}
        self.audible = True
        self.scenes(game,old_stage,old_state)
        if self.player is None:
            self.stride=0.
            return

        # 진입·재시작·일시정지 복귀 프레임은 현재 상태를 다시 읽은 뒤 다음 이벤트부터 듣는다.
        self.audible = (old_stage is self.stage and old_player is self.player
                        and old_room is self.room and (old_state==self.state
                            or (old_state=='PLAY' and self.state=='STAGE_EXIT')))
        if not self.audible:
            self.previous = self.current.copy()
            self.stride=0.
            self.next_step=12
        if self.state in ('PLAY','ROOM','STAGE_EXIT'):
            self.player_actions(self.player)
        if self.state in ('PLAY','STAGE_EXIT'):
            self.world(game)
        if self.state in ('ROOM','MANAGEMENT'):
            self.room_actions(game)

    def scenes(self, game, old_stage, old_state):
        state = game.state
        if old_state is not None and state!=old_state:
            if state=='TRANSITION':
                self.from_guide = old_state == 'FIELD_GUIDE'
                if self.from_guide:
                    self.cue('guide_depart')
                else:
                    target = game.stage.stage_id if game.transition_swapped else game.stage.next_stage_id
                    self.cue('lift_start' if target=='tower' else 'portal')
            elif state=='SIDE_ROOM_ENTER':
                self.cue('workshop_door' if game.room_entry_kind=='workshop' else 'control_door')
            elif state=='STAGE_EXIT':
                self.cue('door')
            elif state=='FIELD_GUIDE':
                self.cue('page')
            elif state=='STAGE_CLEAR':
                self.cue('mission')
            elif state in MENUS:
                self.cue('ui_ok')
            elif state=='PLAY' and (
                (old_state=='TRANSITION' and not self.from_guide)
                or (old_state!='TRANSITION' and old_stage is not game.stage)
            ):
                self.cue('arrival')
        if self.prior('selection',game.selection)!=game.selection and state==old_state and state in MENUS:
            self.cue('title_move' if state=='TITLE' else 'ui_move')
        if state=='SETTINGS':
            volume = game.settings.effects
            if self.prior('settings_effects',volume)!=volume:
                self.cue('ui_move')
        if self.prior('guide',game.guide_page)!=game.guide_page and state==old_state=='FIELD_GUIDE':
            self.cue('page')
        self.rise('weapon_tip',game.weapon_tip_open,'equip')

        if game.ending is not None:
            ending = game.ending
            elapsed = ending.elapsed
            before = self.prior('ending_elapsed',elapsed)
            if elapsed-before<.25:
                if before<ending.RESTORE_START<=elapsed:
                    self.cue('ending_power')
                if before<ending.RESTORE_START+ending.RESTORE_TIME<=elapsed:
                    self.cue('city_online')
            if before<6.6<=elapsed:
                self.cue('clear')

    def surface(self, x, feet_y):
        if self.room is not None:
            return 'metal' if self.room.kind == 'control' else 'stone'
        if self.stage.stage_id == 'hospital':
            lift = self.stage.lift.solid
            on_lift = lift.left < x < lift.right and abs(feet_y - lift.top) < 1
            return 'metal' if on_lift or feet_y > 145 else 'tile'
        if self.stage.stage_id in ('substation', 'tower') or feet_y > 145:
            return 'metal'
        return 'stone'

    def player_actions(self, player):
        x,y = player.x,player.feet_y
        grounded, velocity = player.motion.on_ground, player.motion.velocity_y
        old_x,old_y,was_grounded,last_velocity = self.prior('position',(x,y,grounded,velocity))
        surface = self.surface(x,y)
        respawned = self.prior('life',player.respawn_count)!=player.respawn_count
        distance = abs(x-old_x)
        if (player.is_moving and grounded and was_grounded and abs(y-old_y)<5
                and distance<35 and player.finisher_motion is None):
            self.stride += distance
            if self.stride>=self.next_step:
                cue = 'foot_run' if player.is_running else 'foot'
                self.cue(f'{cue}_{surface}')
                self.stride -= self.next_step
                self.next_step = 48 if player.is_running else 32
        else:
            self.stride=0.
            self.next_step=12
        old_peak = self.prior('air_peak', y)
        self.current['air_peak'] = y if grounded or was_grounded else max(old_peak, y)
        if not respawned and player.context_motion is None:
            if was_grounded and not grounded and velocity>0:
                self.cue(f'jump_{self.surface(old_x,old_y)}')
            if not was_grounded and grounded and 0 <= old_y-y < 30:
                cue = 'land_heavy' if old_peak-y>86 or last_velocity<-425 else 'land'
                self.cue(f'{cue}_{surface}')

        attack = (player.attack_kind,player.attack_stage,player.attack_elapsed,player.attack_id)
        old_kind,old_stage,old_time,old_id = self.prior('attack',attack)
        kind,stage,elapsed,identity = attack
        if elapsed is not None and (old_time is None or elapsed<old_time or (kind,stage,identity)!=(old_kind,old_stage,old_id)):
            cue = ATTACKS.get(kind)
            if kind=='ground':
                cue = ('blade','blade_second','blade_spin')[stage-1]
            if cue is not None:
                self.cue(cue)
        self.rise('dash_return',player.finisher_motion is not None and player.finisher_motion.returning,'dash_return')
        self.rise('charge',player.heavy_charge is not None,'charge')
        self.rise('halo_aim',player.halo_aim is not None,'ring_ready')
        self.rise('bomb_aim',player.bomb_aim is not None,'bomb_ready')
        self.rise('lantern',player.light is not None,'lantern')
        ring = player.halo
        flight = (id(ring),ring.phase,ring.caught) if ring is not None else (None,None,False)
        old_ring,old_phase,was_caught = self.prior('ring',flight)
        if ring is not None:
            if old_ring != id(ring):
                self.cue('ring_throw')
            elif ring.active and ring.phase=='RETURN' and old_phase!='RETURN':
                self.cue('ring_return',ring.x,ring.y)
            if ring.caught and not was_caught:
                self.cue('ring_catch')
        for bomb in player.bombs:
            self.rise(('bomb',id(bomb)),bomb.exploded,'bomb_blast',bomb.x,bomb.y)

        if self.prior('weapon',player.weapon)!=player.weapon:
            self.cue('equip')
        if respawned:
            self.cue('defeat')
        elif player.health<self.prior('hp',player.health):
            self.cue('player_hit')
        self.current['hp'] = player.health

        effects = player.item_effects
        self.rise('heal',player.heal_effect>0,'heal')
        self.rise('boost',effects.attack_remaining>0,'boost')
        self.rise('shield',effects.shield_remaining>0,'shield')
        self.rise('shield_break',effects.shield_flash>0,'shield_break')
        counts=tuple(player.inventory.counts)
        before=self.prior('inventory',counts)
        for slot,cue in PICKUP_CUES.items():
            if counts[slot]>before[slot]:
                self.cue(cue)
        if player.battery>self.prior('battery',player.battery):
            self.cue('battery')
        if player.money>self.prior('money',player.money):
            self.cue('currency')
        if player.fragments>self.prior('fragments',player.fragments):
            self.cue('fragment')
        if self.prior('notice',player.notice)!=player.notice and player.notice.startswith(
                ('배터리 부족','수량 최대','보유 수량','보유한 광탄이 없습니다')):
            self.cue('deny')

    def world(self, game):
        stage = self.stage
        was_powered = self.prior('main_power',stage.fixture_powered)
        just_powered = stage.fixture_powered and not was_powered
        for enemy in game.enemies:
            key = ('enemy',id(enemy))
            guard_flash = getattr(enemy,'block_flash',0.)
            state = (enemy.state,enemy.health,guard_flash)
            previous,health,block = self.prior(key,state)
            x,y=enemy.x,enemy.feet_y
            if enemy.state!=previous:
                cue = ENEMY_ACTIONS.get(enemy.state)
                if enemy.kind=='brute':
                    if enemy.state in ('WINDUP','LUNGE_WINDUP','RANGED_WINDUP'):
                        cue='brute_warn'
                    elif cue=='shade_attack':
                        cue='brute_attack'
                if cue:
                    self.cue(cue,x,y)
                elif enemy.state=='DYING' and (enemy.death_by_hit or not just_powered):
                    self.cue('enemy_down' if enemy.death_by_hit else 'enemy_fade',x,y)
            if enemy.health<health and (enemy.alive or enemy.death_by_hit):
                cue = HIT_CUES.get(enemy.damage_source,'wraith_hit' if enemy.kind=='wraith' else 'hit')
                if enemy.damage_source=='breaker' and enemy.kind in ('brute','guardian'):
                    cue='armor_break'
                if cue is not None:
                    self.cue(cue,x,y+40)
            if guard_flash>block:
                self.cue('guard',x,y)
            for bolt in enemy.bolts:
                key = ('bolt',id(bolt))
                wave = enemy.kind=='guardian'
                if key not in self.previous and bolt.active:
                    self.cue('wave' if wave else 'shade_shot',bolt.x,bolt.y)
                elif (wave and self.previous.get(key) and not bolt.active
                      and getattr(stage,'defense_remaining',0)>0 and abs(bolt.x-DEFENSE_X)<27):
                    self.cue('defense_hit',DEFENSE_X,y)
                self.current[key]=bolt.active

        director = getattr(stage,'respawns',None)
        if director is not None:
            for point in director.points:
                state = (point.state,point.generation)
                old_state,generation = self.prior(('spawn',point.identity),state)
                if point.state=='WARNING' and old_state!='WARNING':
                    self.cue('spawn_warning',point.x,point.feet_y)
                if point.generation>generation:
                    self.cue('spawn',point.x,point.feet_y)
        for box in getattr(stage,'supply_boxes',()):
            self.rise(('box',box.identity),box.opened,'chest',box.x,box.feet_y)
        cache=getattr(stage,'fragment_cache',None)
        if cache is not None:
            self.rise('cache',cache.opened,'chest',cache.x,cache.feet_y)

        for seal in getattr(stage,'combat_seals',()):
            self.rise(('combat_seal', seal.target), seal.opened and not stage.fixture_powered, 'gate_release')
        if self.prior('fuse',stage.fuse_state)!=stage.fuse_state and stage.fuse_state=='CARRIED':
            self.cue('mission')
        self.stage_devices(stage,game,just_powered)

    def stage_devices(self, stage, game, just_powered):
        stage_id=stage.stage_id
        if stage_id=='residential':
            if just_powered:
                self.cue('residential_relay',*stage.fixture_position)
            if game.bridge_reveal is not None:
                elapsed=game.bridge_reveal.elapsed
                before=self.prior('bridge_motion',elapsed)
                # Give the camera cut its own perspective. A skip should not replay the machinery.
                if elapsed-before<.25:
                    if before<.6<=elapsed:
                        self.cue('bridge')
                    if before+1e-8<.6+stage.BRIDGE_TIME<=elapsed+1e-8:
                        self.cue('bridge_lock')
        elif stage_id=='hospital':
            self.rise('ward_power',stage.ward.activated,'ward_relay',*stage.ward.power_position)
            self.rise('ward_open',stage.ward.gate.is_open,'door',stage.ward.gate.x,stage.ward.gate.feet_y)
            self.rise('a_installed',stage.installed['A'],'hospital_aux',*stage.fixture_position)
            if just_powered:
                self.cue('hospital_mains',*stage.fixture_position)
            self.rise('hospital_transfer',stage.transfer_gate.is_open,'gate_release',
                      stage.transfer_gate.x, stage.transfer_gate.feet_y)
            self.rise('hospital_exit',stage.doors['exit'].is_open,'door',*stage.exit_position)
            if stage.part_count>self.prior('parts',stage.part_count):
                self.cue('collect_part')
        elif stage_id=='substation':
            for index,cue in enumerate(('breaker_aux','breaker_grid')):
                self.rise(('breaker',index),stage.breakers[index],cue,*stage.breaker_positions[index])
            self.rise('core_gate',stage.core_gate.is_open,'door',stage.core_gate.x,stage.core_gate.feet_y)
        elif stage_id=='tower':
            self.rise('boss',stage.boss_started,'boss_awake')
            finish = getattr(game,'guardian_finish',None)
            if finish is not None:
                self.rise('guardian_kneel',finish.elapsed>=KNEEL_AT,'slam',finish.guardian.x,finish.guardian.feet_y)
                self.rise('guardian_break',finish.elapsed>=BREAK_AT,'armor_break',finish.guardian.x,finish.guardian.feet_y+52)
            backflow = stage.backflow
            state = None if backflow is None else (backflow.step,backflow.warning)
            before = self.prior('backflow',state)
            if before!=state and state is not None:
                if not backflow.warning:
                    self.cue('overload')
                elif backflow.step>0:
                    self.cue('wave_warn')
            self.rise('core_cut',stage.core_cut,'cut_core',*stage.core_position)
            self.rise('core_seal',stage.sealed,'seal',*stage.core_position)
            if stage.sealed:
                elapsed=stage.seal_elapsed
                if self.prior('seal_time',elapsed)<CORE_POWER_LINK_AT<=elapsed:
                    self.cue('core_collapse',*stage.core_position)
            self.rise('defense',stage.support_used,'defense',*stage.support_position)
            self.rise('overload',stage.boss_devices.overload_used,'overload',*stage.boss_devices.overload_position)
            self.rise('coil_fall',stage.boss_devices.coil_state=='FALLING','switch',*stage.boss_devices.latch_position)
            self.rise('coil_impact',stage.boss_devices.coil_state=='SPENT','coil',stage.boss_devices.latch_position[0],96)

        if stage_id in ('hospital','substation'):
            lift=stage.lift
            moving=self.prior('lift_moving',lift.moving)
            if moving!=lift.moving:
                self.cue('lift_start' if lift.moving else 'lift_stop',lift.x,lift.y)

    def room_actions(self, game):
        player = self.player
        if game.state=='MANAGEMENT':
            value=(player.money,player.fragments)
            if any(a<b for a,b in zip(value,self.prior('shop',value))):
                self.cue('ui_ok')
            return
        room=game.side_room
        page=(room.panel,room.page)
        if page!=self.prior('room_page',page):
            self.cue('equip' if room.panel=='acquired' else 'page')
        self.rise('repair_started',room.repair_elapsed is not None,'control_solder')
        self.rise('repair_done',player.tower_support_link,'control_link')
