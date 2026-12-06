"""Prepare the expanded original kitchen assets. No original ZIP needed."""
import shutil,subprocess,sys
from pathlib import Path
MODELS="bananas,brass_pan_01,carrot_cake,ceramic_vase_04,croissant,dining_chair_02,dining_table,electric_stove,food_apple_01,food_pears_asian_01,hamburger_buns,lemon,metal_jug,pot_enamel_01,potted_plant_04,tea_set_01,wall_clock,wooden_bowl_01,wooden_bowl_02,wooden_cutting_board,wooden_spoon,yellow_onion"
TEXTURES="marble_01,painted_plaster_wall,wood_floor"
def main():
    kit=Path(__file__).resolve().parents[1]/'engine'/'zack-3d-short'
    scripts=kit/'scripts'
    assert (kit/'ready'/'family_ready.blend').is_file()
    shutil.copytree(kit/'tex',scripts/'tex',dirs_exist_ok=True)
    (scripts/'renders').mkdir(exist_ok=True)
    subprocess.run([sys.executable,'fetch_polyhaven.py',MODELS,TEXTURES],cwd=scripts,check=True,timeout=900)
    for model in MODELS.split(','):
        if not (scripts/'assets'/model/(model+'.gltf')).is_file():raise ValueError('Missing model '+model)
    for tex in TEXTURES.split(','):
        if not list((scripts/'assets'/('tex_'+tex)).glob('*_Diffuse.*')):raise ValueError('Missing texture '+tex)
if __name__=='__main__':main()
