"""핵실 전용 수호자. 예고·갑각 노출·두 단계 패턴을 가진 최종 교전."""
from brute import Brute
from combat import front_box
from guardian_movement import GuardianManeuver, LAND_TIME
from guardian_wave import GroundWave
from power_backflow import EXPOSURE_TIME, PowerBackflow


class CoreGuardian(Brute):
    kind='guardian'
    MAX_HEALTH=280
    TOWER_HEALTH=560
    TOWER_PATTERN=('RUSH_WINDUP','LEAP_WINDUP','WAVE_WINDUP','SLAM_WINDUP')

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.motion.width,self.motion.height=64,124
        self.awake=False;self.phase_shown=False;self.pattern_index=0
        self.extra_wave=0;self.wave_delay=0;self.strike_hit=False
        self.recovery_duration=1.4;self.state='DORMANT'
        self.environment_open_remaining=0;self.environment_stun_remaining=0;self.device_lockout_remaining=0
        self.backflow = None
        self.maneuver = None

    @property
    def phase(self):return 2 if self.health<=self.max_health/2 else 1

    @property
    def guarding(self):
        return (self.alive and self.armor_open_remaining<=0 and self.environment_open_remaining<=0 and
                self.state not in ('RECOVER','STUNNED','RETREAT','LIGHT_WAIT','DARK_PATROL','PHASE_SHIFT'))

    def reset(self):
        super().reset()
        self.awake=False;self.phase_shown=False;self.pattern_index=0
        self.extra_wave=0;self.wave_delay=0;self.strike_hit=False
        self.recovery_duration=1.4;self.state='DORMANT'
        self.environment_open_remaining=0;self.environment_stun_remaining=0;self.device_lockout_remaining=0
        self.backflow = None
        self.maneuver = None

    @property
    def can_receive_device(self):
        return (self.awake and self.alive and self.backflow is None and self.stun_remaining<=0 and self.armor_open_remaining<=0
                and self.environment_open_remaining<=0 and self.device_lockout_remaining<=0
                and self.state not in ('STUNNED','PHASE_SHIFT','RETREAT','LIGHT_WAIT','DARK_PATROL'))

    def receive_environment(self,duration,stagger):
        if not self.can_receive_device:return False
        self.cancel_preparation();self.hit_pause.reset();self.knockback_remaining=0
        self.environment_open_remaining=duration;self.environment_stun_remaining=stagger
        self.device_lockout_remaining=duration+1.5
        self._enter('DEVICE_STUN');self.is_moving=False
        return True

    def cancel_preparation(self):
        self.extra_wave=0;self.attack_event=self.shot_event=None;self.shot_target=None
        self.strike_hit=True
        if self.maneuver is not None:
            self.motion.feet_y=self.maneuver.floor
            self.motion.on_ground=True
            self.maneuver=None

    def start_maneuver(self, kind, player):
        self.maneuver=GuardianManeuver.aim(kind,self.x,self.feet_y,player.x,self.combat_bounds,self.phase)
        if kind=='rush' and abs(self.maneuver.target-self.x)<50:
            self.start_maneuver('leap',player)
            return
        self._enter('RUSH_WINDUP' if kind=='rush' else 'LEAP_WINDUP')

    def advance_maneuver(self):
        move=self.maneuver
        if self.state in ('RUSH_WINDUP','LEAP_WINDUP'):
            if self.state_time>=move.windup-1e-8:
                self._enter('BOSS_RUSH' if move.kind=='rush' else 'BOSS_LEAP')
                self.strike_hit=False
            return
        if self.state=='BOSS_RUSH':
            before=self.x
            if before==move.target and self.state_time>=move.travel:
                self.recover(1.2)
                return
            self.motion.x,_=move.position(self.state_time)
            if not self.strike_hit and before!=self.x:
                self.attack_event=move.rush_box(before,self.x)
        elif self.state=='BOSS_LEAP':
            self.motion.x,self.motion.feet_y=move.position(self.state_time)
            self.motion.on_ground=self.state_time>=move.travel
            if self.motion.on_ground:
                self._enter('LEAP_IMPACT')
                self.attack_event=move.danger_box
        elif self.state=='LEAP_IMPACT':
            if self.state_time>=LAND_TIME:
                self.recover(1.35)
            elif not self.strike_hit:
                self.attack_event=move.danger_box

    def take_damage(self,*args,**kwargs):
        if not self.awake or self.backflow is not None:return False
        hit=super().take_damage(*args,**kwargs)
        if not self.alive:
            self.cancel_preparation();self.clear_projectiles()
        return hit

    def receive_weapon(self,*args,**kwargs):
        if not self.awake or self.backflow is not None:return False
        hit=super().receive_weapon(*args,**kwargs)
        if hit and self.state=='STUNNED':self.cancel_preparation()
        return hit

    def receive_flash(self,*args,**kwargs):
        hit=super().receive_flash(*args,**kwargs)
        if hit:self.cancel_preparation()
        return hit

    def receive_bomb(self,*args,**kwargs):
        hit=super().receive_bomb(*args,**kwargs)
        if hit:self.cancel_preparation();self.recovery_duration=1.5
        return hit

    def mark_attack_contact(self):
        self.strike_hit=True
        if self.backflow is not None:
            self.backflow.hit=True

    def get_attack_box(self):
        if not self.alive or self.state!='BOSS_SLAM' or self.strike_hit:return None
        return self.slam_box()

    def slam_box(self):
        """예고와 타격이 공유하는 실제 범위. 벽 가림도 같은 계산을 사용한다."""
        return front_box(self.x,self.face_dir,8,136,self.feet_y,self.feet_y+90,self.solids)

    def recover(self,duration):
        self.cancel_preparation();self.recovery_duration=duration;self._enter('RECOVER');self.is_moving=False

    def release_wave(self, stage):
        self.bolts.append(GroundWave(self.x+self.face_dir*48,self.feet_y,self.face_dir,
                                     280 if self.phase==2 else 230,right_edge=stage.width-10))

    def update(self,dt,player,stage,light=None):
        dt=max(0,dt);self.solids=stage.solids;self.active_light=light
        self.escape_route=self.combat_bounds;self.attack_event=self.shot_event=None
        self.block_flash=max(0,self.block_flash-dt)
        self.armor_open_remaining=max(0,self.armor_open_remaining-dt)
        was_stunned=self.stun_remaining>0
        self.stun_remaining=max(0,self.stun_remaining-dt)
        if self.impact is not None:
            self.impact.update(dt)
            if not self.impact.active:self.impact=None
        if self.alive and light is not None and light.illuminates(self.get_bb()):
            self.hit_pause.reset();self.knockback_remaining=0
        frozen=self.hit_pause.remaining>0;dt=self.hit_pause.consume(dt)
        if frozen and dt<=0:return
        self.state_time+=dt;self.hurt_time=max(0,self.hurt_time-dt)
        if not self.alive:
            self.is_moving=False
            if self.state_time>=.8:self.state='DEAD'
            return
        if not getattr(stage,'boss_active',False):
            self.awake=False;self.is_moving=False;return
        self.awake=True
        lanes = getattr(stage,'backflow_bounds',None)
        if self.phase==2 and not self.phase_shown and lanes is not None:
            self.phase_shown=True
            self.cancel_preparation()
            self.clear_projectiles()
            self.knockback_remaining=0
            self.stun_remaining=0
            self.armor_open_remaining=0
            self.environment_open_remaining=0
            self.environment_stun_remaining=0
            self.device_lockout_remaining=0
            self.pattern_index=0
            self.backflow=PowerBackflow(*lanes,self.feet_y,player.x,self.x)
            self._enter('BACKFLOW')
            return
        if self.backflow is not None:
            self.backflow.advance(dt)
            if self.backflow.finished:
                self.backflow=None
                self.environment_open_remaining=EXPOSURE_TIME
                self.recover(EXPOSURE_TIME)
            else:
                self.attack_event=self.backflow.hazard(player.get_bb())
            return
        self.environment_open_remaining=max(0,self.environment_open_remaining-dt)
        self.device_lockout_remaining=max(0,self.device_lockout_remaining-dt)
        device_stunned=self.environment_stun_remaining>0
        self.environment_stun_remaining=max(0,self.environment_stun_remaining-dt)
        if self.maneuver is None:
            self._update_knockback(dt)
        else:
            self.knockback_remaining=0
        if light is not None and light.active and light.illuminates(self.get_bb()):
            if self.maneuver is not None:
                self.recover(.8)
            else:
                self.cancel_preparation()
        if self._update_light_response(dt,player,stage,light):
            if self.maneuver is not None:self.cancel_preparation()
            return
        if was_stunned:
            self.cancel_preparation();self.is_moving=False
            if self.stun_remaining<=0:self.recover(1.4)
            return
        if device_stunned:
            self.cancel_preparation();self.is_moving=False
            if self.environment_stun_remaining<=0:self.recover(max(.1,self.environment_open_remaining))
            return
        if self.phase==2 and not self.phase_shown:
            self.phase_shown=True;self.cancel_preparation();self._enter('PHASE_SHIFT');return
        if self.state=='PHASE_SHIFT':
            self.is_moving=False
            if self.state_time>=.75-1e-8:self.recover(1.4)
            return
        if self.state in ('DORMANT','PATROL','RETREAT','LIGHT_WAIT','DARK_PATROL','STUNNED'):
            self.recover(.6);return
        if self.state=='RECOVER':
            self.is_moving=False
            if self.state_time>=self.recovery_duration-1e-8:self._enter('BOSS_CHASE')
            return
        if self.maneuver is not None:
            self.advance_maneuver()
            return
        if self.state=='BOSS_CHASE':
            self.face_dir=1 if player.x>self.x else -1
            pattern=self.TOWER_PATTERN if lanes is not None else ('SLAM_WINDUP','WAVE_WINDUP')
            next_attack=pattern[self.pattern_index%len(pattern)]
            if next_attack=='SLAM_WINDUP':
                if abs(player.x-self.x)>118:
                    self._move(dt,self.face_dir,85 if self.phase==2 else 72,stage);return
            if next_attack in ('RUSH_WINDUP','LEAP_WINDUP'):
                self.start_maneuver('rush' if next_attack=='RUSH_WINDUP' else 'leap',player)
            else:
                self._enter(next_attack)
            self.pattern_index+=1;self.is_moving=False;return
        if self.state=='SLAM_WINDUP':
            if self.state_time>=(.65 if self.phase==2 else .85)-1e-8:
                self._enter('BOSS_SLAM');self.strike_hit=False
            return
        if self.state=='BOSS_SLAM':
            if self.state_time<.24:self.attack_event=self.get_attack_box()
            else:self.recover(1.4)
            return
        if self.state=='WAVE_WINDUP':
            if self.state_time>=(.8 if self.phase==2 else 1)-1e-8:
                self.release_wave(stage);self.extra_wave=1 if self.phase==2 else 0
                self.wave_delay=.45;self._enter('WAVE_RELEASE')
            return
        if self.state=='WAVE_RELEASE':
            self.wave_delay-=dt
            if self.extra_wave and self.wave_delay<=1e-8:
                self.release_wave(stage);self.extra_wave=0
            if not self.extra_wave and self.state_time>=.5:self.recover(1.5)

    def draw(self,camera_x=0,signals=True):
        if self.state=='DEAD':return
        from enemy_art import draw_enemy
        rotation=0
        if self.maneuver is not None:
            from guardian_attacks_view import draw_maneuver_body
            frame,rotation=draw_maneuver_body(self,camera_x)
        else:
            frame=5 if not self.alive else 4 if self.hurt_time>0 or self.state in ('PHASE_SHIFT','RECOVER','DEVICE_STUN') else 1 if self.state=='SLAM_WINDUP' else 2 if self.state=='BOSS_SLAM' else 3 if self.state in ('WAVE_WINDUP','WAVE_RELEASE','BACKFLOW') else 0
        draw_enemy(self,'core_guardian',frame,camera_x,opacity_scale=.65 if not self.awake else 1,
                   rotation=rotation,feet_pivot=True)
        if signals:self.draw_signals(camera_x)

    def draw_signals(self,camera_x=0,show_health=True):
        from guardian_view import draw_guardian_signals
        draw_guardian_signals(self,camera_x)
