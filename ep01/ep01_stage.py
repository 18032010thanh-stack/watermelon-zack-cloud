"""EP01 camera and world settings over the verified staircase geometry."""
import math
from stage import Stage, _smooth_keys

class EP01Stage(Stage):
    world_top_step = 32

    def __init__(self, frame, progress):
        self.frame = int(frame)
        self.progress = float(progress)
        # Preserve the same projection throughout; late V1 projection keys
        # were specific to that film and would move treads under EP01 feet.
        self._projection_back_lift = 0.0
        self._projection_front_offset = (0.0, 0.0)

    def camera(self, frame=None):
        f = self.frame if frame is None else frame
        keys = [
            (0, .99, 4, 0), (60, 1.00, 4, 0),
            (165, 1.06, 12, 5), (210, 1.12, 25, 18),
            (250, 1.04, 10, 8), (355, 1.00, 4, 4),
            (450, 1.02, 5, 5), (510, 1.08, 20, 15),
            (550, 1.10, 28, 12), (600, 1.19, 78, 12),
            (700, 1.20, 82, 15), (755, 1.13, 43, 12),
            (795, 1.07, 18, 10), (845, 1.04, 8, 5),
            (875, 1.02, 6, 2), (940, 1.02, 6, 2),
            (960, 1.05, 12, 8), (1000, 1.08, 22, 14),
            (1040, 1.02, 15, 8), (1050, 1.00, 10, 0),
            (1090, .83, 0, -14), (1106, .83, 0, -14),
        ]
        zoom = _smooth_keys(f, [(v[0],v[1]) for v in keys])
        dx = _smooth_keys(f, [(v[0],v[2]) for v in keys])
        dy = _smooth_keys(f, [(v[0],v[3]) for v in keys])
        return dict(zoom=zoom,cx=510.0,cy=1100.0,dx=dx,dy=dy,
                    shake_x=0.0,shake_y=0.0,roll=0.0)
