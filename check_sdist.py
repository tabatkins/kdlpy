from __future__ import annotations

import os
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Sequence
from pathlib import Path


class SdistCheckError(Exception):
    """Raised when a built source distribution fails verification."""


def verifySdist(sdistPath: Path, pytestCmd: Sequence[str] | None = None) -> None:
    """Unpack an sdist archive into a temp directory and run pytest against it."""
    cmd = list(pytestCmd) if pytestCmd is not None else [sys.executable, "-m", "pytest"]
    cleanEnv = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}

    with tempfile.TemporaryDirectory() as tmpDir:
        extractDir = Path(tmpDir)
        with tarfile.open(sdistPath, "r:gz") as archive:
            archive.extractall(extractDir, filter="data")

        entries = [entry for entry in extractDir.iterdir() if entry.is_dir()]
        if len(entries) != 1:
            msg = f"Expected a single top-level directory in {sdistPath.name}, found {len(entries)}."
            raise SdistCheckError(msg)
        sdistRoot = entries[0]

        if not (sdistRoot / "kdl" / "__init__.py").is_file():
            msg = f"Source distribution {sdistPath.name} is missing kdl/__init__.py."
            raise SdistCheckError(msg)

        if (sdistRoot / "upstream_tests" / "benchmarks").exists():
            msg = f"Source distribution {sdistPath.name} unexpectedly includes upstream_tests/benchmarks."
            raise SdistCheckError(msg)

        subprocess.run(cmd, cwd=sdistRoot, env=cleanEnv, check=True)


def buildAndVerifySdist(projectRoot: Path) -> None:
    """Build an sdist without build isolation into a temp directory and verify it."""
    with tempfile.TemporaryDirectory() as tmpDir:
        outDir = Path(tmpDir)
        subprocess.run(
            [sys.executable, "-m", "build", "--sdist", "--no-isolation", "--outdir", str(outDir), str(projectRoot)],
            check=True,
        )
        sdists = sorted(outDir.glob("*.tar.gz"))
        if len(sdists) != 1:
            msg = f"Expected a single sdist tarball in {outDir}, found {len(sdists)}."
            raise SdistCheckError(msg)
        verifySdist(sdists[0])


def main() -> None:
    try:
        buildAndVerifySdist(Path(__file__).resolve().parent)
    except SdistCheckError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode or 1)


if __name__ == "__main__":
    main()
