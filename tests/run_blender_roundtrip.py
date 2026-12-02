"""Run the installed Blender add-on against a standard CC/iClone FBX export."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fbx", type=Path, help="Exported character FBX with a matching JSON sidecar")
    parser.add_argument("--blender", required=True, type=Path, help="Path to the Blender executable")
    parser.add_argument("--module", default="cc_blender_tools-2_4_0", help="Installed add-on module name")
    args = parser.parse_args()
    source = args.fbx.resolve(strict=True)
    blender = args.blender.resolve(strict=True)
    if source.suffix.lower() != ".fbx" or not source.with_suffix(".json").is_file():
        parser.error("Supply a character FBX with its matching JSON sidecar.")

    # Embedded textures can be unpacked beside the import on export. Keep
    # both import and export inside the same disposable package.
    with tempfile.TemporaryDirectory(prefix="ccic-roundtrip-") as folder:
        root = Path(folder)
        inputs = root / "input"
        inputs.mkdir()
        shutil.copy2(source, inputs)
        for suffix in (".json", ".fbxkey", ".3dxProfile", ".ccFacialProfile"):
            sidecar = source.with_suffix(suffix)
            if sidecar.is_file():
                shutil.copy2(sidecar, inputs)
        for relative in (Path(source.stem + ".fbm"), Path("textures") / source.stem):
            if (source.parent / relative).is_dir():
                shutil.copytree(source.parent / relative, inputs / relative)
        config = root / "config"
        config.mkdir()
        output = root / "output"
        output.mkdir()
        script = Path(__file__).with_name("blender_roundtrip.py")
        subprocess.run(
            [str(blender), "--factory-startup", "--background", "--python-exit-code", "1",
             "--python", str(script), "--", args.module, str(inputs / source.name), str(output)],
            env={**os.environ, "BLENDER_USER_CONFIG": str(config)},
            check=True,
        )
        if not (output / "passed.json").is_file():
            raise RuntimeError("Blender did not complete the round-trip checks.")


if __name__ == "__main__":
    main()
