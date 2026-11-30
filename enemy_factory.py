from enemy import Shade
from brute import Brute
from wraith import Wraith
from core_guardian import CoreGuardian


def create_enemy(placement):
    actor={'shade':Shade,'brute':Brute,'wraith':Wraith,'guardian':CoreGuardian}[placement.kind]
    return actor(placement.x,placement.feet_y,identity=placement.identity,
                 combat_bounds=placement.bounds,can_shoot=placement.ranged,max_health=placement.max_health)
