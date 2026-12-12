"""EP01 absolute frame event contract. Authored timing, not measured source cues."""
FPS = 30
FRAME_COUNT = 1107
TASK_ID = 'stair-forward-ep01-20261211'
BRANCH = 'stair-forward-ep01-20261211'
REVISION = 'r08b'
SEED = 411201
EVENTS = {
    'trophy_touch': 128,
    'mirror_assist': 208,
    'mirror_break': 230,
    'npc_parry': 285,
    'npc_dodge': 310,
    'npc_kick': 338,
    'clock_setup': 470,
    'trip': 510,
    'support': 516,
    'chain_attach': 560,
    'hand_grab': 600,
    'chain_break': 720,
    'hand_release': 756,
    'shadow_contact': 805,
    'shadow_repel': 836,
    'clock_throw': 878,
    'clock_catch': 892,
    'clock_return': 906,
    'clock_hit': 918,
    'final_block': 984,
    'final_push': 1013,
}
BEATS = [
    ('race', 0, 75), ('false_success', 75, 165),
    ('success_illusion', 165, 255), ('social_pressure', 255, 360),
    ('motivation_fades', 360, 450), ('clock_setup', 450, 540),
    ('pulled_down', 540, 660), ('rise_together', 660, 780),
    ('fight_together', 780, 855), ('clock_callback', 855, 960),
    ('teamwork', 960, 1050), ('continue', 1050, 1107),
]

def beat_at(frame):
    return next(b[0] for b in BEATS if b[1] <= frame < b[2])
