"""Promote existing checked GitHub assets; do not build or silently retry creation."""

import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import re
import sys
import tomllib
from urllib.parse import quote
from datetime import datetime, timezone

from .provider_http import Http, HttpFailure, Refused, UnknownWrite
from .provider_adapters import Modrinth, Curseforge, require
from .provider_state import Github, GithubState, canonical
from .provider_recovery import recover_pre_entry
from .targets import artifact_names, resolve_targets



def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def config(path):
    value = json.loads(path.read_text())
    require(set(value) == {"schemaVersion", "modrinth", "curseforge", "publication"}
            and value["schemaVersion"] == 2, "Unsupported provider configuration")
    require(set(value["modrinth"]) == {"projectId"}
            and re.fullmatch(r"[A-Za-z0-9]{8}", value["modrinth"]["projectId"]), "Invalid Modrinth project ID")
    require(set(value["curseforge"]) == {"projectId"}
            and type(value["curseforge"]["projectId"]) is int and value["curseforge"]["projectId"] > 0,
            "Invalid CurseForge project ID")
    policy = value["publication"]
    require(set(policy) == {"environment", "dependencies"}
            and policy["environment"] == "client_or_server_prefers_both", "Unreviewed environment policy")
    seen = set()
    for dep in policy["dependencies"]:
        require(set(dep) == {"targetKey", "type", "modrinth", "curseforge"}
                and dep["type"] in {"required", "optional"}
                and dep["targetKey"] in {"fabricApiVersion", "modMenuVersion", "jeiVersion", "emiVersion"}
                and dep["targetKey"] not in seen, "Malformed or duplicated dependency policy")
        seen.add(dep["targetKey"])
        require(re.fullmatch(r"[A-Za-z0-9]{8}", dep["modrinth"])
                and set(dep["curseforge"]) == {"projectId", "slug"}
                and type(dep["curseforge"]["projectId"]) is int and dep["curseforge"]["projectId"] > 0
                and re.fullmatch(r"[a-z0-9][a-z0-9-]*", dep["curseforge"]["slug"]), "Invalid dependency identity")
    require(seen == {"fabricApiVersion", "modMenuVersion", "jeiVersion", "emiVersion"},
            "Required reviewed relationship policies are missing")
    return value


def checksums(data, algorithm, expected):
    result = {}
    for line in data.decode("ascii").splitlines():
        match = re.fullmatch(r"([a-f0-9]+)  ([A-Za-z0-9_.+-]+)", line)
        require(match is not None, "Malformed checksum manifest")
        checksum, name = match.groups()
        require(len(checksum) == hashlib.new(algorithm).digest_size * 2 and name not in result,
                "Duplicate or invalid checksum")
        result[name] = checksum
    require(set(result) == expected, "Checksum manifest is not the complete release asset selection")
    return result


def plan(github, settings, tag, directory, *, common_manifest=False):
    require(re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag), "Select an existing stable v<major>.<minor>.<patch> release")
    release = github.api("releases/tags/" + quote(tag, safe=""))
    require(not release["draft"] and release["published_at"] and release["tag_name"] == tag,
            "Provider promotion requires an already published GitHub release")
    revision = github.api("commits/" + quote(tag, safe=""))["sha"]
    matrix = json.loads(github.source("gradle/minecraft-targets.json", revision))
    pins = tomllib.loads(github.source("gradle/libs.versions.toml", revision).decode())["versions"]
    # The allowlisted pre-manifest release keeps its original filenames.
    prefix = "re-form" if common_manifest else "reform"
    # Keep the original recovery keys and intent digests when fetching through the new URL.
    repository = github.repository
    if not common_manifest and repository == "inherent-design/re-form":
        repository = "inherent-design/reform"
    targets = resolve_targets(matrix, pins, prefix=prefix)
    properties = github.source("gradle.properties", revision).decode().splitlines()
    require("mod_version=" + tag[1:] in properties, "Release tag and original source version differ")
    expected = {n for t in targets for n in artifact_names(t, tag[1:], prefix=prefix).values()}
    expected.add(f"{prefix}-{tag[1:]}-source.zip")
    if common_manifest:
        expected.add("release-manifest.json")
    assets = {a["name"]: a for a in release["assets"]}
    require(len(assets) == len(release["assets"]) and set(assets) == expected | {"SHA256SUMS", "SHA512SUMS"},
            "Release assets are incomplete, duplicated, or unexpected")
    require(all(a["state"] == "uploaded" and 0 < a["size"] <= 100 * 1024 * 1024 for a in assets.values())
            and sum(a["size"] for a in assets.values()) <= 300 * 1024 * 1024, "Release asset budget/state differs")
    sums = {a: checksums(github.http.download(assets[n]["browser_download_url"]), a, expected)
            for a, n in [("sha256", "SHA256SUMS"), ("sha512", "SHA512SUMS")]}
    directory.mkdir(parents=True, exist_ok=True)
    for name in sorted(expected):
        destination = directory / name
        hashes = {a: sums[a][name] for a in sums}
        if destination.exists():
            require(destination.is_file() and not destination.is_symlink(), "Unsafe retained release asset")
            data = destination.read_bytes()
            require(all(hashlib.new(a, data).hexdigest() == h for a, h in hashes.items()),
                    "Retained release asset conflicts; do not overwrite it")
        else:
            data = github.http.download(assets[name]["browser_download_url"], hashes)
            require(all(hashlib.new(a, data).hexdigest() == h for a, h in hashes.items()),
                    "Release asset hash differs from its manifests")
            with destination.open("xb") as stream:
                stream.write(data)
        require(len(data) == assets[name]["size"], "GitHub asset byte length differs")
    if common_manifest:
        from ..contracts import validate
        from ..io import read_json
        manifest = validate("release-manifest", read_json(directory / "release-manifest.json"))
        require(manifest["source"] == {"repository": github.repository, "sha": revision}
                and manifest["tag"] == tag and manifest["version"] == tag[1:]
                and manifest["project"]["repository"] == github.repository
                and manifest["project"]["artifactPrefix"] == prefix
                and manifest["project"]["modId"] == "re_form"
                and {r["filename"] for r in manifest["artifacts"]} == expected - {"release-manifest.json"},
                "Common manifest source or payload roles differ")
        require(release["prerelease"] == (manifest["channel"] != "release"),
                "Common manifest channel differs from GitHub publication")
        require(manifest["notes"]["selectedSha256"] == hashlib.sha256((release["body"] or "").encode()).hexdigest(),
                "Release notes changed since inspected manifest")
        for record in manifest["artifacts"]:
            require(all(record[a] == sums[a][record["filename"]] for a in sums)
                    and record["size"] == assets[record["filename"]]["size"], "Manifest hashes differ")
        require({(t["key"],t["game"],t["loader"],t["java"]) for t in manifest["targets"]} ==
                {(t["project"],t["minecraftVersion"],t["loader"],t["java"]) for t in targets},
                "Manifest target selection differs")
    entries = []
    notes = release["body"] or ""
    require(bool(notes.strip()), "Release notes must be inspected and present")
    channel = manifest["channel"] if common_manifest else "beta" if release["prerelease"] else "release"
    for target in targets:
        name = artifact_names(target, tag[1:], prefix=prefix)["binary"]
        data = (directory / name).read_bytes()
        common = {"repository": repository, "releaseId": release["id"], "tag": tag,
                  "sourceRevision": revision, "target": target["project"], "filename": name,
                  "size": len(data), "sha1": hashlib.sha1(data).hexdigest(),
                  "sha256": sums["sha256"][name], "sha512": sums["sha512"][name]}
        deps = [d for d in settings["publication"]["dependencies"] if target.get(d["targetKey"])]
        version = f"{tag[1:]}+mc{target['minecraftVersion']}-{target['loader']}"
        title = f"re:form {tag[1:]} · {target['minecraftVersion']} · {target['loader']}"
        mr = {"provider": "modrinth", **common, "metadata": {
            "project_id": settings["modrinth"]["projectId"], "version_number": version, "name": title,
            "changelog": notes, "game_versions": [target["minecraftVersion"]], "loaders": [target["loader"]],
            "version_type": channel, "featured": False, "status": "listed",
            "environment": settings["publication"]["environment"], "file_parts": ["file"], "primary_file": "file",
            "dependencies": [{"project_id": d["modrinth"], "dependency_type": d["type"]} for d in deps]}}
        loader = {"fabric": "Fabric", "neoforge": "NeoForge"}[target["loader"]]
        game = target["minecraftVersion"]
        family = "Minecraft " + ".".join(game.split(".")[:2]) if game.startswith("1.") else game
        types = [(game, family), (loader, "Modloader"), (f"Java {target['java']}", "Java"),
                 ("Client", "Environment"), ("Server", "Environment")]
        relations = [{"slug": d["curseforge"]["slug"], "projectID": d["curseforge"]["projectId"],
                      "kind": d["type"]} for d in deps]
        cf = {"provider": "curseforge", **common, "projectId": settings["curseforge"]["projectId"],
              "gameVersionTypes": types, "gameVersionNames": [n for n, _ in types], "relations": relations,
              "notes": notes, "metadata": {"displayName": title, "changelog": "<pre>" + html.escape(notes) + "</pre>",
                  "changelogType": "html", "releaseType": channel, "isMarkedForManualRelease": False,
                  "relations": {"projects": [{"slug": d["slug"], "projectID": d["projectID"],
                      "type": {"required": "requiredDependency", "optional": "optionalDependency"}[d["kind"]]}
                      for d in relations]}}}
        for entry in (mr, cf):
            project = entry.get("projectId", entry.get("metadata", {}).get("project_id"))
            entry["key"] = digest([repository, entry["provider"], project, tag, target["project"]])
            entry["intentDigest"] = digest(entry)
            entries.append(entry)
    require(github.api("releases/tags/" + quote(tag, safe="")) == release
            and github.api("commits/" + quote(tag, safe=""))["sha"] == revision,
            "Release metadata/assets or tag changed during verification; no upload")
    return {"schemaVersion": 1, "repository": repository, "tag": tag, "sourceRevision": revision,
            "releaseId": release["id"], "configurationDigest": digest(settings), "entries": entries}


def promote(entry, adapter, state, directory, mode):
    record, revision = state.read(entry["key"])
    if record is not None:
        require(record["intentDigest"] == entry["intentDigest"], "Existing publication intent conflicts; no upload")
    else:
        record = {"schemaVersion": 1, "intentDigest": entry["intentDigest"], "intent": entry, "state": "planned"}

    def save(**changes):
        nonlocal record, revision
        record = {**record, **changes, "observedAt": datetime.now(timezone.utc).isoformat()}
        revision = state.write(entry["key"], record, revision)

    value = adapter.reconcile(entry, record)
    if value is None:
        if record["state"] in {"submitting", "unknown", "accepted", "pending", "public"} or record.get("providerId"):
            raise Refused("Original upload is not currently observable; retain its receipt and reconcile, never create again")
        require(mode == "publish", "No matching publication exists; this command cannot create it")
        metadata = adapter.prepare(entry)
        # This durable CAS must be confirmed before entering the one non-idempotent request.
        save(state="submitting", submittedMetadata=metadata)
        try:
            provider_id = adapter.create(entry, (directory / entry["filename"]).read_bytes(), metadata)
        except UnknownWrite:
            save(state="unknown")
            raise
        except HttpFailure as error:
            save(state="rejected", rejectionStatus=error.status)
            raise
        save(state="accepted", providerId=provider_id)
        value = adapter.reconcile(entry, record)
        if value is None:
            save(state="pending", reason="Accepted ID is not yet readable; do not create again")
            return record
    save(state="accepted", providerId=value["id"])
    result = adapter.verify_public(entry, value)
    # These fields describe this observation. Git history retains prior outcomes;
    # an old pending reason or URL must not survive a fresh successful check.
    for field in ("reason", "url", "providerStatus", "providerStatusName", "anonymousVisible"):
        if field not in result:
            record.pop(field, None)
    save(**result)
    return record
