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
