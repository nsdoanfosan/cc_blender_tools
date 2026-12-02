# Local installation and recovery

The Blender 5.2 module `cc_blender_tools-2_4_0` is a directory junction to this
repository. Its module name stays stable so existing Blender preferences remain
valid. This build integrates the upstream `2_4_4` release
(`ad3292c2b65d5bc5f2263255e3f9ee40411bf529`) with the fork's Kimodo Data Link
requests and the installed optional collider notification. Its shader and
compositor libraries (`_LIB423.blend` and `_LIB500.blend`) come from that tag.
The original 2.4.2 installation is preserved at `codex/collider-pipeline-20260910`.

The upstream axis-angle implementation now includes the local correction to read
`(angle, x, y, z)` and leave a valid axis when resetting transforms.

Validate registration and rotation conversion without saving preferences:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --factory-startup --background --python-exit-code 1 --python 'C:\Users\PARK\Documents\GitHub\reallusion-cc-blender-tools\tests\blender_rotation_smoke.py'
```

The smoke test uses `default_set=False`; it never calls `save_userpref`.
The updater's local status directory is preserved separately and must not be
committed. Blender 5.1's independent installation was not changed.

The matching Reallusion plugin is kept at
`C:\Users\PARK\Documents\GitHub\reallusion-iclone-blender-pipeline`, version
2.4.4. The Blender and Reallusion repositories must both be deployed for a
paired Data Link update.

### Character round-trip from the command line

From this repository, supply a standard CC/iClone character FBX and its adjacent
JSON export. Keep the FBX key, profiles and exported texture directories beside
the FBX when testing those inputs.

```powershell
python tests/run_blender_roundtrip.py 'D:\Exports\Example\Example.fbx' --blender 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
```

For a differently named installation, pass `--module <installed-module-name>`.
The command stages the character package in a temporary directory, imports it
through CC/iC Tools, exports a new FBX and JSON, and reimports the FBX. It
compares bone names and the mesh, vertex, shape key and material counts. A
supplied FBX key must match the output byte-for-byte. Success prints
`CC_ROUNDTRIP_PASS` with counts. Failure returns a nonzero exit code. The
factory session uses temporary preferences and the wrapper removes its files.
