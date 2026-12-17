"""Execute declared checks once and retain actual results and canonical distributions."""

import hashlib
import os
import platform
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import time
import tomllib
import zipfile
import xml.etree.ElementTree as ET

from . import __version__
from .contracts import SCHEMAS, validate, validate_value
from .io import Refused, beneath, digest, hashes, read_json, write_json
from .project import artifact_selection, git, load, render, targets, version

TOOL_ROOT = Path(__file__).resolve().parents[1]


def tooling_identity(config):
    sha = git(TOOL_ROOT, "rev-parse", "HEAD")
    if sha != config["tooling"]["sha"] or git(TOOL_ROOT, "status", "--porcelain"):
        raise Refused("Tooling must be the declared clean inspected commit")
    return {"repository": config["tooling"]["repository"], "sha": sha, "version": __version__}


def source_identity(root, config, env):
    sha = git(root, "rev-parse", "HEAD")
    if env.get("GITHUB_SHA") and env["GITHUB_SHA"] != sha:
        raise Refused("Caller checkout differs from the selected GitHub source")
    if env.get("GITHUB_REPOSITORY") and env["GITHUB_REPOSITORY"] != config["project"]["repository"]:
        raise Refused("Caller repository differs from project configuration")
    run = None
    if env.get("GITHUB_RUN_ID"):
        run = {"id": int(env["GITHUB_RUN_ID"]), "attempt": int(env["GITHUB_RUN_ATTEMPT"])}
    return {"repository": config["project"]["repository"], "sha": sha,
            "ref": env.get("GITHUB_REF"), "event": env.get("GITHUB_EVENT_NAME", "local"), "run": run,
            "dirty": bool(git(root, "status", "--porcelain"))}


def inspect_artifact(path, role, target, config, selected_version):
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 100 * 1024 * 1024:
        raise Refused("Installable/source artifact must be a bounded ordinary file")
    if role == "pom":
        data = path.read_bytes()
        if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
            raise Refused("POM entities are not admitted")
        try:
            parsed = ET.fromstring(data)
        except ET.ParseError as error:
            raise Refused("Malformed POM") from error
        found = parsed.find("{*}version")
        if found is None or found.text != selected_version:
            raise Refused("POM version differs from the selected source")
        return
    try:
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
            names = [e.filename for e in entries]
            if len(entries) > 20000 or len(names) != len(set(names)):
                raise Refused("Archive entries are duplicated or exceed the allowance")
            if sum(e.file_size for e in entries) > 512 * 1024 * 1024:
                raise Refused("Uncompressed archive exceeds its allowance")
            for entry in entries:
                name = PurePosixPath(entry.filename)
                if (name.is_absolute() or ".." in name.parts or "\\" in entry.filename
                        or ":" in entry.filename or stat.S_ISLNK(entry.external_attr >> 16)):
                    raise Refused("Archive contains unsafe paths or symbolic links")
            if archive.testzip() is not None:
                raise Refused("Archive CRC validation failed")
            if role == "sources":
                if not any(n.endswith(".java") for n in names) or any(n.endswith(".class") for n in names):
                    raise Refused("Source archive does not match its declared role")
                return
            if target["loader"] == "fabric":
                from .io import loads
                info = loads(archive.read("fabric.mod.json"))
                identity, built_version = info.get("id"), info.get("version")
            else:
                info = tomllib.loads(archive.read("META-INF/neoforge.mods.toml").decode())
                mods = info.get("mods", [])
                selected = [m for m in mods if m.get("modId") == config["project"]["modId"]]
                if len(selected) != 1:
                    raise Refused("Native mod metadata is missing or ambiguous")
                identity, built_version = selected[0]["modId"], selected[0].get("version")
            if identity != config["project"]["modId"] or built_version != selected_version:
                raise Refused("Native mod identity/version differs from checked source")
    except (zipfile.BadZipFile, KeyError, UnicodeError, tomllib.TOMLDecodeError) as error:
        raise Refused("Artifact is not an installable archive for its declared target/role") from error


def copy_record(root, source, output, relative_output):
    destination = beneath(output, relative_output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise Refused("Artifact copy conflicts with retained output")
    before = hashes(source)
    shutil.copyfile(source, destination)
    if hashes(destination) != before or hashes(source) != before:
        raise Refused("Artifact changed while retaining checked bytes")
    return {"path": relative_output, **before}


def inventory_names(config, selected_targets, selected_version):
    if not config["security"]["enabled"]:
        return []
    return sorted({render(rule, config, target, selected_version)
                   for rule in config["security"]["inventories"] for target in selected_targets})


def observed_environment(config,env):
    java=[]
    for requested in config['checks']['java']:
        homes=[env.get('JAVA_HOME_'+requested+'_X64'),env.get('JAVA_HOME_'+requested+'_ARM64')]
        home=next((h for h in homes if h),None)
        observed=None
        if home:
            try:
                command=Path(home)/'bin'/('java.exe' if os.name=='nt' else 'java')
                probe=subprocess.run([str(command),'-version'],capture_output=True,text=True,timeout=10)
                if probe.returncode==0:observed=(probe.stderr or probe.stdout).strip()[:4096]
            except (OSError,subprocess.TimeoutExpired):pass
        java.append({'requested':requested,'observed':observed})
    return {'python':platform.python_version(),'system':platform.system(),'release':platform.release(),
            'machine':platform.machine(),'java':java}


def run_checks(root, runner, *, config_path="mod-workflows.json", output=None,
               profile="release", env=None):
    root = Path(root).resolve()
    env = dict(os.environ if env is None else env)
    config = load(root, config_path)
    if runner not in config["checks"]["runners"] or profile not in {"release", "maintenance", "security"}:
        raise Refused("Select a configured runner and supported check profile")
    inventory_only = profile == 'security'
    if inventory_only and (runner != 'ubuntu-24.04' or not config['security']['enabled']
                           or 'maintenance' not in config['security']):
        raise Refused('Security preparation requires configured Linux inventory commands')
    tool = tooling_identity(config)
    source = source_identity(root, config, env)
    selected_version = version(root, config)
    selected_targets = targets(root, config)
    output = beneath(root, output or "build/mod-workflows/" + ('security' if inventory_only else runner))
    result = {"schemaVersion": 1, "kind": "check", "status": "succeeded", "source": source,
              "tooling": tool, "configurationDigest": digest(config), "runner": runner,
              "profile": profile, "version": selected_version, "targets": selected_targets,
              "checks": [], "artifacts": [], "inventories": [], "diagnostics": [],
              "environment":observed_environment(config,env),
              "omissions": ["Build/package checks do not establish native, GPU, gameplay, or audible qualification."]}
    # Reject unsupported source contexts before project commands or attempt creation.
    # Validation after execution remains necessary for the actual retained results.
    validate_value(source, read_json(SCHEMAS / 'check-result.schema.json')['properties']['source'],
                   '$.source')
    output.mkdir(parents=True, exist_ok=False)
    failed = False
    steps = ([{**s, 'runners': [runner]} for s in config['security']['maintenance']['steps']]
             if inventory_only else config['checks']['steps'])
    if inventory_only:
        result['omissions'].append('Inventory preparation only; no build/package qualification or release eligibility.')
    for step in steps:
        row = {"id": step["id"], "argv": step["argv"], "status": "skipped", "exitCode": None, "seconds": None}
        result["checks"].append(row)
        if runner not in step["runners"] or failed:
            continue
        print("Checking " + step["id"], file=sys.stderr, flush=True)
        started = time.monotonic()
        try:
            code = subprocess.run(step["argv"], cwd=root, env=env, stdout=sys.stderr, stderr=sys.stderr).returncode
        except OSError:
            code = 127
        row.update(status="succeeded" if code == 0 else "failed", exitCode=code,
                   seconds=round(time.monotonic() - started, 3))
        failed |= code != 0
    try:
        if not failed:
            for artifact in ([] if inventory_only else artifact_selection(config, selected_targets, selected_version)):
                path = beneath(root, artifact["input"], file=True)
                target = next(t for t in selected_targets if t["key"] == artifact["target"])
                inspect_artifact(path, artifact["role"], target, config, selected_version)
                result["artifacts"].append({**copy_record(root, path, output, "bundle/" + artifact["filename"]),
                                            **{k: artifact[k] for k in ("filename", "target", "role")}})
            if config["security"]["enabled"] and runner.startswith("ubuntu-"):
                inv_root = beneath(root, config["security"]["inventoryRoot"])
                for name in inventory_names(config, selected_targets, selected_version):
                    path = beneath(inv_root, name, file=True)
                    result["inventories"].append(copy_record(root, path, output, "inventories/" + name))
    except (OSError, Refused) as error:
        failed = True
        result["checks"].append({"id": "artifact-validation", "argv": [], "status": "failed",
                                 "exitCode": None, "seconds": 0})
        result["omissions"].append(str(error))
    # Diagnostics are retained on both success and failure; missing optional patterns are not a pass gate.
    retained, total = set(), 0
    for pattern in config["checks"]["diagnostics"]:
        for path in sorted(root.glob(pattern)):
            if path.is_dir():
                continue
            rel = path.relative_to(root).as_posix()
            if rel in retained:
                continue
            try:
                path = beneath(root, rel, file=True)
                if len(retained) >= 1000 or total + path.stat().st_size > 25 * 1024 * 1024:
                    raise Refused("Configured diagnostic allowance reached; additional files omitted")
                result["diagnostics"].append(copy_record(root, path, output, "diagnostics/" + rel))
                retained.add(rel)
                total += path.stat().st_size
            except (OSError, Refused) as error:
                if str(error) not in result["omissions"]:
                    result["omissions"].append(str(error))
    after = git(root, "rev-parse", "HEAD")
    dirty = bool(git(root, "status", "--porcelain"))
    if source["sha"] != after or source["dirty"] or dirty:
        failed = True
        result["source"]["dirty"] = True
        result["omissions"].append("Source changed or was dirty; this result is ineligible for release.")
    result["status"] = "failed" if failed else "succeeded"
    validate("check-result", result)
    write_json(output / "check-result.json", result)
    return result
