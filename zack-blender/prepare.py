import hashlib, io, os, subprocess, sys, zipfile
from pathlib import Path
EXPECTED = "745c1954569c7021ddc9306c434ed2759809e0bf65d917c431389dc761fba05f"
MODELS = "bananas,brass_pan_01,carrot_cake,ceramic_vase_04,croissant,dining_chair_02,dining_table,electric_stove,food_apple_01,food_pears_asian_01,hamburger_buns,lemon,metal_jug,pot_enamel_01,potted_plant_04,tea_set_01,wall_clock,wooden_bowl_01,wooden_bowl_02,wooden_cutting_board,wooden_spoon,yellow_onion"
TEXTURES = "marble_01,painted_plaster_wall,wood_floor"
def extract_safe(z, dest):
    for entry in z.infolist():
        if not (dest / entry.filename).resolve().is_relative_to(dest.resolve()):
            raise ValueError("Unsafe archive path")
    if z.testzip() is not None:
        raise ValueError("Corrupt archive")
    z.extractall(dest)
def prepare(source, dest):
    import shutil
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise ValueError("Original archive hash mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        inner = z.read("Zack-Blender-Pack/zack-3d-short.zip")
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        extract_safe(z, dest)
    kit = dest / "zack-3d-short"
    scripts = kit / "scripts"
    shutil.copytree(kit / "tex", scripts / "tex", dirs_exist_ok=True)
    (scripts / "renders").mkdir(exist_ok=True)
    subprocess.run([sys.executable, "fetch_polyhaven.py", MODELS, TEXTURES], cwd=scripts, check=True)
    for model in MODELS.split(","):
        assert (scripts / "assets" / model / (model + ".gltf")).is_file(), model
    for tex in TEXTURES.split(","):
        assert list((scripts / "assets" / ("tex_" + tex)).glob("*_Diffuse.*")), tex
if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        assert len(EXPECTED) == 64 and int(EXPECTED, 16)
        assert len(set(MODELS.split(","))) == 22
        assert len(set(TEXTURES.split(","))) == 3
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                z.writestr("../escape", "test")
            with zipfile.ZipFile(b) as z:
                try: extract_safe(z, p / "out")
                except ValueError: pass
                else: raise AssertionError("Traversal not rejected")
        print("Adapter self-test PASS")
    else:
        prepare(Path(sys.argv[1]), Path(sys.argv[2]))
