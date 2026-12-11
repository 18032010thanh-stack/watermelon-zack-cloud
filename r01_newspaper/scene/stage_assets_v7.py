"""Acquired stage fixtures and folding chairs for the R01 festival.

Both helpers return an independent, floor-anchored root.  Animate that root to
tip or move the complete object during the flood; no replacement mesh is made.
At yaw zero the lens / chair front faces local -Y and +Z is upright.
"""
import math


def _placed_asset(R, filename, name, loc, height, yaw, parent):
    from full_sets import asset
    root = asset(filename, height)
    root.name = name
    root.parent = parent
    root.location = loc
    root.rotation_euler.z = math.radians(yaw)
    for index, child in enumerate(root.children_recursive):
        child.name = name + '_%03d' % index
    root['source_file'] = filename
    root['geometry_origin'] = 'Acquired GLB; original vertices and topology'
    root['floor_anchor'] = True
    root['local_front'] = '-Y'
    return root


def spotlight(R, name='stage_spotlight_imported', loc=(0, 0, 0),
              height=2.8, yaw=0, parent=None):
    """Import the CC0 iPoly3D moving-head spotlight, preserving its materials.

    The existing white lens material is emissive; this adds no light object,
    beam cone, haze, procedural housing, or new geometry.
    """
    root = _placed_asset(R, 'stage_spotlight_ipoly3d.glb', name, loc,
                         height, yaw, parent)
    root['source_creator'] = 'iPoly3D'
    root['source_license'] = 'CC0-1.0'
    return root


def folding_chair(R, name='stage_folding_chair_imported', loc=(0, 0, 0),
                  height=3.6, yaw=0, parent=None, source_grey=True):
    """Import the CC BY 4.0 vinish.dev chair, optionally matching source colour.

    Only the black seat and back-panel material slots are replaced by a grey
    blue finish.  The real steel frame, hinges, rubber feet, curved panels and
    all mesh vertices remain.  Set source_grey=False for the author's finish.
    """
    root = _placed_asset(R, 'folding_chair_vinish.glb', name, loc,
                         height, yaw, parent)
    if source_grey:
        seat = R.material('stage_folding_chair_grey_v7', '#82939f', .42)
        for child in root.children_recursive:
            if child.type != 'MESH':
                continue
            child.data = child.data.copy()
            for index, material in enumerate(list(child.data.materials)):
                if material and material.name.split('.')[0] in ('Plastic_Black', 'Vinyl_Black'):
                    child.data.materials[index] = seat
    root['source_creator'] = 'vinish.dev'
    root['source_license'] = 'CC-BY-4.0'
    root['source_changes'] = ('Scaled and recolored for R01' if source_grey
                              else 'Scaled for R01')
    return root
