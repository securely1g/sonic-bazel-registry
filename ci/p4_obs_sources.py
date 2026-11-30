"""Stage the P4 module's declared OBS source archives for a self-hosted Bazel test."""

import argparse
import ast
import base64
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen


MODULES = {"p4lang-pi", "p4lang-bmv2", "p4c"}
ORIGIN = "https://downloadcontent.opensuse.org/repositories/home:/p4lang/Debian_11/"
FILENAME = re.compile(r"p4lang-(?:pi|bmv2|p4c)_[0-9.]+(?:-[0-9]+\.debian\.tar\.xz|\.orig\.tar\.gz)")


def sources(registry, module, version):
    if module not in MODULES or not re.fullmatch(r"[0-9A-Za-z.+-]+", version):
        raise ValueError("Invalid P4 module or version")
    entry = registry / "modules" / module / version
    primary = json.loads((entry / "source.json").read_text())
    if not primary["url"].startswith(ORIGIN):
        return {}  # Historical versions retain their original download path.
    result = {}

    def record(url, sha256):
        if not url.startswith(ORIGIN):
            return
        name = url.removeprefix(ORIGIN)
        if not FILENAME.fullmatch(name) or not re.fullmatch(r"[0-9a-f]{64}", sha256):
            raise ValueError(f"Invalid archive declared by {module} {version}")
        if result.setdefault(name, sha256) != sha256:
            raise ValueError(f"Conflicting digests for {name}")

    algorithm, encoded = primary["integrity"].split("-", 1)
    if algorithm != "sha256":
        raise ValueError("Expected SHA-256 for P4 sources")
    record(primary["url"], base64.b64decode(encoded, validate=True).hex())
    recipe = entry / "MODULE.bazel"
    files = [recipe]
    if module == "p4c":
        files.append(entry / "overlay/bazel/source.bzl")
    for path in files:
        for call in ast.walk(ast.parse(path.read_text())):
            if not isinstance(call, ast.Call):
                continue
            args = {kw.arg: kw.value for kw in call.keywords}
            if "sha256" in args and ("urls" in args or "url" in args):
                urls = ast.literal_eval(args["urls"]) if "urls" in args else [ast.literal_eval(args["url"])]
                for url in urls:
                    record(url, ast.literal_eval(args["sha256"]))
            if "steps" in args:
                for raw in ast.literal_eval(args["steps"]):
                    step = json.loads(raw)
                    if step["op"] == "archive":
                        for url in step["urls"]:
                            record(url, step["sha256"])
            if (module == "p4lang-bmv2" and isinstance(call.func, ast.Name)
                    and call.func.id == "bazel_dep" and ast.literal_eval(args["name"]) == "p4lang-pi"):
                for name, digest in sources(registry, "p4lang-pi", ast.literal_eval(args["version"])).items():
                    record(ORIGIN + name, digest)
    return result


def stage(expected, directory, verify_only):
    for name, digest in expected.items():
        path = directory / name
        if verify_only:
            with path.open("rb") as archive:
                if hashlib.file_digest(archive, "sha256").hexdigest() != digest:
                    raise ValueError(f"SHA-256 mismatch for {name}")
        else:
            directory.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=directory) as tmp:
                candidate = Path(tmp) / name
                with urlopen(ORIGIN + name, timeout=90) as source, candidate.open("wb") as archive:
                    shutil.copyfileobj(source, archive)
                stage({name: digest}, Path(tmp), True)
                candidate.replace(path)
        print(name, digest)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("module")
    cli.add_argument("version")
    cli.add_argument("directory", type=Path)
    cli.add_argument("--verify-only", action="store_true")
    args = cli.parse_args()
    stage(sources(Path(__file__).resolve().parents[1], args.module, args.version),
          args.directory, args.verify_only)
