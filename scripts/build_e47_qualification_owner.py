"""Build an explicitly requested external one-shot owner bundle; never launch it."""

from pathlib import Path
import argparse
import hashlib
import json
import plistlib
import shutil
import subprocess


def main() -> None:
    repo = Path(__file__).resolve().parents[1]
    resources = repo / "scripts/e47_qualification_owner"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(repo):
        raise ValueError("build output must be outside the repository")
    output.mkdir()
    for name in ("ProductionOwner.m", "synthetic-work.py"):
        shutil.copyfile(resources / name, output / name)
    app = output / "ProductionOwner.app"
    (app / "Contents/MacOS").mkdir(parents=True)
    info = {
        "CFBundleExecutable": "ProductionOwner",
        "CFBundleIdentifier": "org.ariadna.e47.production-owner01",
        "CFBundleName": "Ariadna Finite Qualification Owner",
        "CFBundlePackageType": "APPL",
        "LSUIElement": True,
        "NSSupportsAutomaticTermination": False,
        "NSSupportsSuddenTermination": False,
    }
    with (app / "Contents/Info.plist").open("xb") as h:
        h.write(plistlib.dumps(info))
    commands = [
        [
            "/usr/bin/clang",
            "-fobjc-arc",
            "-framework",
            "AppKit",
            str(output / "ProductionOwner.m"),
            "-o",
            str(app / "Contents/MacOS/ProductionOwner"),
        ],
        ["/usr/bin/codesign", "--force", "--sign", "-", str(app)],
        ["/usr/bin/codesign", "--verify", "--strict", str(app)],
    ]
    receipts = []
    for index, argv in enumerate(commands):
        result = subprocess.run(argv, capture_output=True)
        with (output / ("build-" + str(index) + ".stdout")).open("xb") as h:
            h.write(result.stdout)
        with (output / ("build-" + str(index) + ".stderr")).open("xb") as h:
            h.write(result.stderr)
        receipts.append({"argv": argv, "returncode": result.returncode})
        if result.returncode:
            raise SystemExit(result.returncode)

    def pin(path: Path) -> dict[str, str]:
        return {
            "path": str(path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }

    manifest = {
        "schema": "ariadna-external-owner-build-v1",
        "repo": str(repo),
        "installation": str(output),
        "operations": receipts,
        "sources": {
            name: pin(resources / name)
            for name in ("ProductionOwner.m", "synthetic-work.py")
        },
        "controller": pin(repo / "scripts/e47_qualification_owner.py"),
        "native_binary": pin(app / "Contents/MacOS/ProductionOwner"),
        "launch_performed": False,
        "qualification_performed": False,
    }
    with (output / "build-manifest.json").open("x") as h:
        json.dump(manifest, h, sort_keys=True, indent=2)
        h.write("\n")
    print(
        json.dumps(
            {
                "installation": str(output),
                "build_manifest": pin(output / "build-manifest.json"),
                "launch_performed": False,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
