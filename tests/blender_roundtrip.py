"""Blender-side entry point for run_blender_roundtrip.py."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys

import addon_utils
import bpy


def mesh_stats(meshes):
    return {
        "meshes": len(meshes),
        "vertices": sum(len(mesh.data.vertices) for mesh in meshes),
        "morph_targets": sum(len(mesh.data.shape_keys.key_blocks) - 1 for mesh in meshes if mesh.data.shape_keys),
        "materials": len({slot.material for mesh in meshes for slot in mesh.material_slots if slot.material}),
    }


def digest(path):
    with path.open("rb") as stream:
        checksum = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
        return checksum.digest()


def morph_sets(meshes, utils):
    result = Counter()
    for mesh in meshes:
        shapes = mesh.data.shape_keys
        # FBX stores blend shapes, while Blender may also create a standalone
        # reference key on a mesh that has no blend shapes to export.
        names = []
        if shapes:
            names = sorted(key.name for key in shapes.key_blocks if key != shapes.reference_key)
        result[(utils.strip_name(mesh.name), len(mesh.data.vertices), tuple(names))] += 1
    return result


def roundtrip(addon, source, output):
    entry = bpy.context.preferences.addons.get(addon.__name__)
    if entry is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = addon.__name__
    # A geometry/material round-trip does not need texture baking. The changes
    # apply only to the factory session launched by the wrapper.
    entry.preferences.export_bake_nodes = False
    entry.preferences.export_bake_bump_to_normal = False
    entry.preferences.export_texture_changes = False
    link_id = "cc-roundtrip-fixture"
    assert bpy.ops.cc3.importer(param="IMPORT", filepath=str(source), link_id=link_id,
                                no_rigify=True, zoom=False) == {"FINISHED"}
    cache = addon.vars.props().find_character_by_link_id(link_id)
    assert cache and cache.get_armature(), "Character cache/armature missing"
    rig = cache.get_armature()
    meshes = [obj for obj in rig.children_recursive if obj.type == "MESH"]
    before = mesh_stats(meshes)
    original_morphs = morph_sets(meshes, addon.utils)
    source_keys = sum(len(obj.data.shape_keys.key_blocks) for obj in meshes if obj.data.shape_keys)
    assert before["meshes"] and before["vertices"] and len(rig.data.bones), before
    bone_names = set(rig.data.bones.keys())
    animated_ids = [rig, *(obj.data.shape_keys for obj in meshes if obj.data.shape_keys)]
    bindings = {owner: addon.utils.safe_get_action_slot(owner) for owner in animated_ids}
    if before["materials"]:
        assert any(node.type == "GROUP" for mesh in meshes for slot in mesh.material_slots
                   if slot.material and slot.material.node_tree for node in slot.material.node_tree.nodes), \
            "Character material groups missing"

    fbx = output / "Roundtrip.fbx"
    assert bpy.ops.cc3.exporter(param="EXPORT_CC3", filepath=str(fbx), link_id_override=link_id,
                                include_selected=False, include_anim=False, include_textures=False) == {"FINISHED"}
    for owner, previous in bindings.items():
        assert addon.utils.safe_get_action_slot(owner) == previous, f"Export changed the action/slot of {owner.name}"
    metadata = json.loads(fbx.with_suffix(".json").read_text(encoding="utf-8-sig"))
    assert metadata["Roundtrip"]["Object"]["Roundtrip"]["Meshes"], "Export JSON has no meshes"
    if source.with_suffix(".fbxkey").is_file():
        assert digest(fbx.with_suffix(".fbxkey")) == digest(source.with_suffix(".fbxkey")), "FBX key differs"
    existing = set(bpy.data.objects)
    assert bpy.ops.wm.fbx_import(filepath=str(fbx), use_anim=False) == {"FINISHED"}
    received = set(bpy.data.objects) - existing
    imported_rig, = [obj for obj in received if obj.type == "ARMATURE"]
    assert set(imported_rig.data.bones.keys()) == bone_names, "Round-trip bone names differ"
    received_meshes = [obj for obj in received if obj.type == "MESH"]
    after = mesh_stats(received_meshes)
    assert morph_sets(received_meshes, addon.utils) == original_morphs, "Round-trip named morph targets differ by mesh"
    assert after == before, (before, after)
    report = {"blender": bpy.app.version_string, "addon": addon.bl_info["version"],
              "generation": cache.generation, "bones": len(bone_names),
              "source_shape_keys": source_keys,
              "shape_keys": sum(len(obj.data.shape_keys.key_blocks) for obj in received_meshes if obj.data.shape_keys),
              **after}
    (output / "passed.json").write_text(json.dumps(report), encoding="utf-8")
    print("CC_ROUNDTRIP_PASS", json.dumps(report), flush=True)


if __name__ == "__main__":
    module, input_path, output_path = sys.argv[sys.argv.index("--") + 1:]
    addon = addon_utils.enable(module, default_set=False)
    assert addon, "Could not register " + module
    try:
        roundtrip(addon, Path(input_path), Path(output_path))
    finally:
        addon_utils.disable(module, default_set=False)
