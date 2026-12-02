"""Check the native localhost Data Link or receive one sender-initiated character."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import time

import addon_utils
import bpy


def wait_for(client, condition, timeout):
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() >= deadline or not (client.is_connected or client.is_connecting):
            raise RuntimeError("The local Data Link timed out or disconnected")
        client.loop()
        time.sleep(0.025)


def verify(addon, host, target, folder):
    entry = bpy.context.preferences.addons.get(addon.__name__)
    if entry is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = addon.__name__
    entry.preferences.temp_folder = str(folder)
    assert bpy.ops.ccic.datalink(param="GOB_START") == {"FINISHED"}
    client = addon.link.get_link_service()
    packet = {}

    def on_receive(opcode, data):
        if opcode == addon.link.OpCodes.CHARACTER:
            packet.update(addon.link.decode_to_json(data))

    client.received.connect(on_receive)
    try:
        wait_for(client, lambda: client.is_connected, 15)
        local_version = ".".join(str(n) for n in addon.bl_info["version"])
        if client.remote_app != host or client.plugin_version != local_version:
            raise RuntimeError(f"Unexpected sender: {client.remote_app}, plug-in {client.plugin_version}")
        receipt = {"host": client.remote_app, "host_version": client.remote_version, "plugin": client.plugin_version,
                   "blender": bpy.app.version_string, "addon": addon.bl_info["version"]}
        print("CC_DATALINK_CONNECTED", json.dumps(receipt), flush=True)
        if target:
            wait_for(client, lambda: bool(packet), 300)
            if packet.get("name") != target or packet.get("type") != "AVATAR":
                raise RuntimeError(f"Unexpected character packet for {packet.get('name')!r}")
            cache = addon.vars.props().find_character_by_link_id(packet["link_id"])
            assert cache and cache.get_armature(), "Character packet did not produce an imported armature"
            fbx = Path(cache.import_file).resolve(strict=True)
            if folder not in fbx.parents or fbx.stat().st_size == 0:
                raise RuntimeError("Expected the sender FBX and JSON in the new output directory")
            data = json.loads(fbx.with_suffix(".json").read_text(encoding="utf-8-sig"))
            json_meshes = data[fbx.stem]["Object"][fbx.stem]["Meshes"]
            assert json_meshes, "Sender JSON has no mesh definitions"
            rig = cache.get_armature()
            meshes = [obj for obj in rig.children_recursive if obj.type == "MESH"]
            vertices = sum(len(obj.data.vertices) for obj in meshes)
            materials = {slot.material for obj in meshes for slot in obj.material_slots if slot.material}
            assert vertices and len(rig.data.bones), "Empty imported character"
            if any(mesh.get("Materials") for mesh in json_meshes.values()):
                assert materials, "Sender JSON declares materials but none were assigned"
            receipt.update(actor=target, fbx=str(fbx), generation=cache.generation,
                           bones=len(rig.data.bones), meshes=len(meshes), vertices=vertices,
                           shape_keys=sum(len(o.data.shape_keys.key_blocks) for o in meshes if o.data.shape_keys),
                           materials=len(materials))
        print("CC_DATALINK_PASS", json.dumps(receipt), flush=True)
    finally:
        client.received.disconnect(on_receive)
        bpy.ops.ccic.datalink(param="DISCONNECT")


def main():
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use Blender --factory-startup --background to run this check.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=("cc", "iclone"), required=True)
    parser.add_argument("--module", default="cc_blender_tools-2_4_0")
    parser.add_argument("--receive", metavar="ACTOR_NAME", help="Wait for one named avatar sent by the host")
    parser.add_argument("--output", type=Path, help="New directory for the received FBX package")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if bool(args.receive) != bool(args.output):
        parser.error("--receive and --output must be supplied together.")
    with tempfile.TemporaryDirectory(prefix="ccic-link-") as scratch:
        folder = Path(scratch)
        if args.output:
            folder = args.output.resolve()
            folder.mkdir(exist_ok=False)
        addon = addon_utils.enable(args.module, default_set=False)
        assert addon, "Could not register the installed add-on"
        try:
            verify(addon, {"cc": "Character Creator", "iclone": "iClone"}[args.host], args.receive, folder)
        finally:
            addon_utils.disable(args.module, default_set=False)


if __name__ == "__main__":
    main()
