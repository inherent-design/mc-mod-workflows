"""Resolve one caller's declared owners without guessing targets or executing old code."""

from pathlib import Path
import re
import subprocess
import tomllib

from .contracts import validate
from .io import Refused, beneath, digest, read_json, relative

PROVIDER_CREDENTIALS = {
    'modrinth': ('MODRINTH_TOKEN',),
    'curseforge': ('CURSEFORGE_TOKEN', 'CURSEFORGE_API_TOKEN'),
}


def provider_secret_names(config):
    """Bind selected credential roles to explicit caller secret names, never values or fallbacks."""
    providers = config['providers']
    if not providers['enabled']:
        return {}
    selected = (providers['platforms'] if providers['profile'] == 'mod-v1'
                else PROVIDER_CREDENTIALS)
    names = {name: name for platform in selected for name in PROVIDER_CREDENTIALS[platform]}
    overrides = providers.get('secretNames', {})
    if set(overrides) - names.keys():
        raise Refused('Secret bindings must name only credentials of enabled providers')
    if any(not isinstance(name, str) or not re.fullmatch(r'[A-Z_][A-Z0-9_]{0,254}', name)
           or name.startswith('GITHUB_') for name in overrides.values()):
        raise Refused('Provider secret names must be ordinary GitHub secret identifiers')
    return {**names, **overrides}


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def properties(path):
    result = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "!")):
            continue
        if "=" not in line:
            raise Refused("Properties input needs explicit key=value entries")
        key, value = line.split("=", 1)
        if key in result:
            raise Refused("Duplicate properties key: " + key)
        result[key] = value
    return result


def load(root, config="mod-workflows.json"):
    root = Path(root).resolve()
    value = validate("mod-workflows", read_json(beneath(root, config, file=True)))
    if value["tooling"]["sha"] == "0" * 40:
        raise Refused("Select an inspected tooling revision, not a placeholder")
    for section, field in [("version", "file"), ("release", "notesConfig")]:
        beneath(root, value[section][field], file=True)
    runners = set(value["checks"]["runners"])
    steps = value["checks"]["steps"]
    if any(s["id"] in {"artifact-validation"} for s in steps) or len({s["id"] for s in steps}) != len(steps) or any(not set(s["runners"]) <= runners for s in steps):
        raise Refused("Check IDs must be unique and use configured runners")
    if any(not any(r in s["runners"] for s in steps) for r in runners):
        raise Refused("Every runner requires a real project check")
    for pattern in value["checks"]["diagnostics"]:
        relative(pattern)
    for rule in value["checks"]["artifacts"].values():
        relative(rule)
    if value["security"]["enabled"]:
        if "ubuntu-24.04" not in runners:
            raise Refused("Security inventory currently requires the qualified ubuntu-24.04 lane")
        from .security import exact_advisories, provided_packages
        policy = read_json(beneath(root, value["security"]["policy"], file=True))
        try:
            if value['security'].get('policyFormat', 'provided-packages-v1') == 'exact-advisories-v1':
                exact_advisories(policy)
            else:
                provided_packages(policy)
        except ValueError as error:
            raise Refused('Invalid security policy: ' + str(error)) from None
        beneath(root, value["security"]["scannerConfig"], file=True)
        if "requiredPackages" in value["security"]:
            from .security import required_maven_packages
            required_maven_packages(read_json(beneath(root, value["security"]["requiredPackages"]["file"], file=True)))
        maintenance = value['security'].get('maintenance')
        if maintenance:
            selected = maintenance['steps']
            if (len({s['id'] for s in selected}) != len(selected)
                    or any(s['id'] == 'artifact-validation' for s in selected)):
                raise Refused('Maintenance security command IDs must be unique')
            if 'schedule' in maintenance and len(maintenance['schedule'].split()) != 5:
                raise Refused('Maintenance security schedule needs five cron fields')
        relative(value["security"]["inventoryRoot"])
        for rule in value["security"]["inventories"]:
            relative(rule)
    if value["providers"]["enabled"]:
        delivery = value['providers']
        if delivery['profile'] == 're-form-v2':
            project = value["project"]
            if (project["repository"], project["modId"], project["artifactPrefix"]) != (
                    "inherent-design/re-form", "re_form", "re-form"):
                raise Refused('Historical re:form provider profile cannot describe another mod')
            beneath(root, delivery['config'], file=True)
        else:
            platforms = set(delivery['platforms'])
            identities = set()
            for dep in delivery['dependencies']:
                if set(dep) != {'targets', 'type'} | platforms:
                    raise Refused('Every declared dependency needs identities for exactly the enabled providers')
                if '*' in dep['targets'] and dep['targets'] != ['*']:
                    raise Refused('An all-target dependency cannot also list individual targets')
                for platform in platforms:
                    project = dep[platform] if platform == 'modrinth' else dep[platform]['projectId']
                    for target in dep['targets']:
                        identity = (platform, project, target)
                        if identity in identities:
                            raise Refused('Duplicate provider dependency relationship')
                        identities.add(identity)
    provider_secret_names(value)
    return value


def version(root, config):
    source = config["version"]
    path = beneath(root, source["file"], file=True)
    data = properties(path) if source["format"] == "properties" else read_json(path)
    value = data.get(source["key"])
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.-]+)?", value):
        raise Refused("Version source does not contain a complete supported version")
    return value


def targets(root, config):
    selected = config["targets"]
    if selected["format"] == "minecraft-matrix-v1":
        matrix = read_json(beneath(root, selected["matrix"], file=True))
        with beneath(root, selected["pins"], file=True).open("rb") as stream:
            pins = tomllib.load(stream)["versions"]
        if set(matrix) != {"schemaVersion", "targets"} or matrix["schemaVersion"] != 1:
            raise Refused("Unsupported authoritative Minecraft matrix")
        raw = []
        for row in matrix["targets"]:
            resolved = dict(row)
            for name, ref in row.items():
                if name.endswith("VersionRef"):
                    if ref not in pins:
                        raise Refused("Unknown target pin: " + ref)
                    resolved[name[:-3]] = pins[ref]
            raw.append({"key": row["project"], "game": resolved["minecraftVersion"],
                        "loader": row["loader"], "java": row["java"], "factsDigest": digest(resolved)})
    elif selected["format"] == "properties-target-v1":
        values = properties(beneath(root, selected["file"], file=True))
        game = values.get(selected["gameKey"])
        raw = [{"key": selected["key"], "game": game, "loader": selected["loader"],
                "java": selected["java"], "factsDigest": digest({"selection": selected, "game": game})}]
    else:
        data = read_json(beneath(root, selected["file"], file=True))
        if set(data) != {"schemaVersion", "targets"} or data["schemaVersion"] != 1:
            raise Refused("Unsupported resolved target source")
        raw = [{**r, "factsDigest": digest(r)} for r in data["targets"]]
    if not 1 <= len(raw) <= 16 or len({r["key"] for r in raw}) != len(raw):
        raise Refused("Targets must have distinct bounded identities")
    if len({(r["game"], r["loader"]) for r in raw}) != len(raw):
        raise Refused("Duplicate game/loader target")
    # Reuse the public check schema's target contract for exact types and field selection.
    from .contracts import SCHEMAS, validate_value
    schema = read_json(SCHEMAS / "check-result.schema.json")["properties"]["targets"]
    validate_value(raw, schema)
    return raw


def render(template, config, target, selected_version):
    values = {"prefix": config["project"]["artifactPrefix"], "version": selected_version,
              "key": target["key"], "game": target["game"], "loader": target["loader"]}
    if any(name not in values for name in re.findall(r"\{([^}]+)\}", template)):
        raise Refused("Unknown artifact template field")
    result = template
    for name, value in values.items():
        result = result.replace("{" + name + "}", str(value))
    if "{" in result or "}" in result:
        raise Refused("Malformed artifact template")
    relative(result)
    return result


def artifact_selection(config, selected_targets, selected_version):
    result = []
    for target in selected_targets:
        stem = f"{config['project']['artifactPrefix']}-{selected_version}-mc{target['game']}-{target['loader']}"
        for role, rule in config["checks"]["artifacts"].items():
            suffix = {"binary": ".jar", "sources": "-sources.jar", "pom": ".pom"}[role]
            result.append({"input": render(rule, config, target, selected_version),
                           "filename": stem + suffix, "target": target["key"], "role": role})
    if len({r["input"] for r in result}) != len(result) or len({r["filename"] for r in result}) != len(result):
        raise Refused("Artifact roles/targets collide; declare actual distinct inputs")
    return result


def providers_on_publication(config):
    selected = config['providers']
    return selected['enabled'] and (selected['profile'] == 're-form-v2' or selected.get('trigger', 'manual') == 'published')
