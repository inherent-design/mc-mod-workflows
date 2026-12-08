"""Validate the checked-in JSON Schema subset and additional cross-field invariants.

Schemas are also usable by standard Draft 2020-12 validators. Unsupported schema
keywords fail here rather than silently admitting data. No project schema executes code.
"""

from pathlib import Path
import re

from .io import Refused, read_json

SCHEMAS = Path(__file__).resolve().parents[1] / "schemas"
KEYWORDS = {"$schema", "$id", "title", "description", "type", "properties", "required",
            "additionalProperties", "items", "minItems", "maxItems", "uniqueItems", "enum",
            "const", "pattern", "minLength", "maxLength", "minimum", "maximum", "oneOf",
            "minProperties", "maxProperties"}


def matches_type(value, name):
    return {"object": lambda: isinstance(value, dict), "array": lambda: isinstance(value, list),
            "string": lambda: isinstance(value, str), "integer": lambda: type(value) is int,
            "number": lambda: type(value) in (int, float), "boolean": lambda: type(value) is bool,
            "null": lambda: value is None}[name]()


def validate_value(value, schema, location="$"):
    if set(schema) - KEYWORDS:
        raise Refused("Unsupported schema keyword: " + str(set(schema) - KEYWORDS))
    if "oneOf" in schema:
        admitted = 0
        for branch in schema["oneOf"]:
            try:
                validate_value(value, branch, location)
                admitted += 1
            except Refused:
                pass
        if admitted != 1:
            raise Refused(location + " must match exactly one supported shape")
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(matches_type(value, t) for t in types):
            raise Refused(location + " has an invalid type")
    if "const" in schema and (type(value) is not type(schema["const"]) or value != schema["const"]):
        raise Refused(location + " has an unsupported constant/version")
    if "enum" in schema and not any(type(value) is type(v) and value == v for v in schema["enum"]):
        raise Refused(location + " is not a supported value")
    if isinstance(value, dict):
        if not schema.get('minProperties', 0) <= len(value) <= schema.get('maxProperties', 100000):
            raise Refused(location + ' has an invalid property count')
        props = schema.get("properties", {})
        if set(schema.get("required", [])) - set(value):
            raise Refused(location + " is missing required fields")
        if schema.get("additionalProperties") is False and set(value) - set(props):
            raise Refused(location + " has unknown fields: " + str(sorted(set(value) - set(props))))
        for key in value.keys() & props.keys():
            validate_value(value[key], props[key], location + "." + key)
    if isinstance(value, list):
        if not schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", 100000):
            raise Refused(location + " has an invalid item count")
        if schema.get("uniqueItems") and any(value[i] == value[j] for i in range(len(value)) for j in range(i)):
            raise Refused(location + " contains duplicates")
        if "items" in schema:
            for i, item in enumerate(value):
                validate_value(item, schema["items"], f"{location}[{i}]")
    if isinstance(value, str):
        if not schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", 1000000):
            raise Refused(location + " has invalid length")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            raise Refused(location + " has an invalid format")
    if type(value) in (int, float):
        if not schema.get("minimum", float("-inf")) <= value <= schema.get("maximum", float("inf")):
            raise Refused(location + " is outside its accepted range")
    return value


def validate(name, value):
    return validate_value(value, read_json(SCHEMAS / (name + ".schema.json")))
