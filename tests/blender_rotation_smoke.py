"""Run with Blender --factory-startup --background --python-exit-code 1 --python this_file.

Loads the installed CC/iC add-on without changing or saving user preferences.
"""
import math
import sys
from pathlib import Path
import addon_utils
import bpy
from mathutils import Quaternion, Vector

addon = addon_utils.enable("cc_blender_tools-2_4_0", default_set=False)
assert addon is not None, "CC/iC Blender Tools failed to register"
utils = sys.modules[addon.__name__ + ".utils"]
obj = bpy.data.objects.new("_cc_rotation_regression", None)
try:
    for filename, group in ((addon.lib.LIB423, 'rl_head_shader'), (addon.lib.LIB500, 'RL_Post_Compositor')):
        with bpy.data.libraries.load(str(Path(addon.__file__).parent / filename)) as (source, _):
            assert group in source.node_groups, (filename, group)

    obj.rotation_mode = "AXIS_ANGLE"
    obj.rotation_axis_angle = (math.pi / 2.0, 0.0, 0.0, 1.0)
    actual = utils.get_transform_rotation(obj) @ Vector((1.0, 0.0, 0.0))
    assert (actual - Vector((0.0, 1.0, 0.0))).length < 1e-5, actual

    obj.rotation_axis_angle = (0.7, 1.0, 2.0, 3.0)
    actual = utils.get_transform_rotation(obj)
    expected = Quaternion(Vector((1.0, 2.0, 3.0)), 0.7)
    assert abs(abs(actual.dot(expected)) - 1.0) < 1e-5, (actual, expected)

    utils.reset_object_transform(obj)
    axis = Vector(obj.rotation_axis_angle[1:])
    assert axis.length > 0, "Reset must leave a valid rotation axis"
    assert abs(obj.rotation_axis_angle[0]) < 1e-5
    print("CC_ROTATION_SMOKE_PASS")
finally:
    bpy.data.objects.remove(obj)
    addon_utils.disable(addon.__name__, default_set=False)
