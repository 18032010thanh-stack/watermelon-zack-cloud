"""Editable cloud contours drawn from the reaction-shot landmarks.

These are filled Blender curves, not a texture, image plane, or generated image.
The fixed-camera drawing is placed at a real background depth in the scene.
"""
import math
import bpy
from assets.environment_helpers import material


def build_reaction_cloud(collection, parent, y=44.):
    width=(y-.60)*36/50
    def path(name,points,color,depth=0):
        curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='2D'
        curve.resolution_u=5;curve.render_resolution_u=5;curve.fill_mode='BOTH'
        spline=curve.splines.new('BEZIER');spline.bezier_points.add(len(points)-1)
        for bp,(px,py) in zip(spline.bezier_points,points):
            bp.co=(12.90+(px/960-.5)*width,3.10+(.5-py/540)*width*540/960,0)
            bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
        spline.use_cyclic_u=True
        obj=bpy.data.objects.new(name,curve);collection.objects.link(obj)
        obj.parent=parent;obj.rotation_euler.x=math.pi/2;obj.location.y=y-depth
        curve.materials.append(material(name+' fill',color))
        return obj
    outline=[(43,195),(59,185),(65,166),(82,162),(91,145),(111,141),
        (114,121),(134,115),(145,94),(170,91),(186,83),(208,88),
        (218,63),(240,56),(257,56),(270,59),(281,55),(294,57),
        (303,49),(326,51),(340,67),(348,83),(344,94),(357,107),
        (356,125),(379,139),(383,159),(404,172),(414,187),(437,193),
        (446,206),(421,216),(399,210),(382,216),(368,209),(353,213),
        (335,206),(315,209),(290,201),(272,206),(245,200),(214,203),
        (185,195),(165,202),(137,198),(112,198),(93,205),(69,204),(53,201)]
    result=[path('Cumulus outer silhouette',outline,'#b8cde4')]
    patches=[
      ([(48,187),(62,181),(65,166),(83,161),(91,145),(112,140),(114,121),
        (135,114),(145,94),(170,91),(187,83),(206,88),(216,96),(213,113),
        (195,125),(180,125),(175,144),(158,154),(143,151),(132,167),(115,174),
        (95,170),(86,183),(68,184),(61,196),(49,197)],'#f8fbfc'),
      ([(202,88),(217,64),(241,57),(258,57),(270,61),(280,56),(293,60),
        (305,50),(326,52),(340,68),(345,84),(342,96),(355,108),(353,125),
        (334,133),(310,125),(290,133),(270,124),(252,124),(240,113),(221,111)],'#ffffff'),
      ([(199,134),(213,120),(232,121),(247,133),(265,132),(278,142),
        (289,157),(305,161),(304,177),(285,187),(263,183),(246,189),
        (222,179),(204,182),(190,170),(180,165),(187,147)],'#f7fbff'),
      ([(320,139),(335,134),(354,134),(377,143),(381,159),(402,175),
        (410,188),(429,194),(437,205),(419,208),(403,203),(389,206),
        (376,197),(358,197),(349,185),(332,184),(319,170)],'#f9fcff'),
      ([(89,182),(108,180),(120,187),(140,180),(158,184),(174,179),
        (187,187),(205,193),(190,196),(174,193),(163,198),(141,193),
        (121,194),(109,191),(98,200),(86,198)],'#e1ebf5'),
      ([(217,67),(228,75),(226,93),(240,103),(251,103),(259,113),
        (242,112),(229,105),(218,105),(211,94)],'#d5e4f2'),
      ([(149,102),(145,117),(154,128),(169,130),(175,124),(174,139),
        (160,144),(144,135),(137,120)],'#d2e2f2'),
      ([(294,136),(312,140),(319,151),(326,164),(340,172),(352,173),
        (356,185),(336,184),(322,178),(311,160),(301,154)],'#d4e3f2')]
    for index,(points,color) in enumerate(patches):
        result.append(path('Cumulus painted facet %02d'%index,points,color,.04+index*.005))
    return result
