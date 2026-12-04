"""Generate a thin Claude entry for selected installed skill members."""

from __future__ import annotations

import json
import posixpath
import re
from hashlib import sha256
from string import Template
from urllib.parse import unquote, urlsplit

from .data import identifier, path, require, string, version
from .codex import _metadata_guidance


_CURRENT_TEMPLATE_SHA256 = "aa66af90683cc6432639fd9f0e4429d7de1a8a487a2d5547eae9c89871d4701a"
_V2_TEMPLATE_SHA256 = frozenset((_CURRENT_TEMPLATE_SHA256, "11eeedac1452cc78e9ab7726791c5032b2379815ea15e8fb0f8fb11d921d032e", "4a0ef01a22ecb4511e003da9998274d8c1a4ec482b6acf03c8f4c508a9efd966"))


def project_entry_v2(template_bytes: bytes, package_id: str, package_version: str,
                     description: str, destinations: dict[str, str],
                     *, configuration: dict | None, skill_naming: str = "original",
                     configuration_path: str = ".ai/custom/framework.json",
                     metadata_version: int | None = None, knowledge_consumption: bool = False,
                     tool_support: bool = False) -> tuple[str, bytes]:
    """Render a selected skill, preserving authenticated historical templates."""
    require(type(template_bytes) is bytes
            and sha256(template_bytes).hexdigest() in _V2_TEMPLATE_SHA256,
            "Claude v2 renderer requires its exact v2 template")
    package_id = identifier(package_id, "package_id")
    package_version = version(package_version, "package_version")
    description = string(description, "description")
    require(configuration is None or type(configuration) is dict,
            "configuration must be an object or null")
    require(configuration_path in (".ai/custom/framework.json", ".ai/project/framework.json"),
            "unsupported configuration convention")
    require(type(destinations) is dict
            and all(type(member) is str and type(target) is str
                    for member, target in destinations.items()),
            "destinations must map selected member paths to installed paths")
    require({"SKILL.md", "skill-package.yaml"} <= destinations.keys(),
            "selected skill must include its entrypoint and metadata")
    require(all(path(member, "member") == member
                and path(target, "destination") == target
                and target == f".ai/core/skills/{package_id}/{member}"
                for member, target in destinations.items()),
            "Claude v2 destinations must contain only the selected skill's installed members")
    require(len(set(destinations.values())) == len(destinations),
            "Claude v2 destinations must be unique")

    from .data import runtime_skill_name
    runtime_name = runtime_skill_name(package_id, skill_naming)
    destination = f".claude/skills/{runtime_name}/SKILL.md"
    directory = posixpath.dirname(destination)

    def relative(member: str) -> str:
        return posixpath.relpath(destinations[member], directory)

    require(configuration is None or type(configuration) is dict, "configuration must be an object or null")
    require(configuration is None or "kind" not in configuration or configuration["kind"] == "instruction-settings",
            "unknown configuration kind")
    if configuration is None:
        configuration_guidance = (
            "This package declares `configuration: null`. It needs no framework "
            "configuration file or managed record store. Obtain only the target "
            "inputs required by the selected operation."
        )
    elif configuration.get("kind") == "instruction-settings":
        configuration_guidance = (
            "This package has optional project-owned instruction settings. Read the "
            "explicitly selected project configuration anew for each operation and "
            "validate only its declared namespace/schema. With no selected settings, "
            "use the package defaults; an empty issue route is fully unspecified. "
            "Do not create a configuration file or record store implicitly. "
            "Settings select no credentials or execution authority."
        )
    else:
        configuration_guidance = (
            "Obtain the caller's explicit `project_root`, configuration selection "
            f"and operation. The project-owned `{configuration_path}` is not "
            "supplied by this entry. Pass the chosen configuration path explicitly "
            "under the installed skill's contract; do not infer it from the "
            "current working directory."
        )

    template = Template(template_bytes.decode("utf-8", errors="strict"))
    values = {
        "runtime_name": runtime_name,
        "description": json.dumps(description, ensure_ascii=False),
        "package_identity": f"{package_id}@{package_version}",
        "installed_entrypoint": relative("SKILL.md"),
        "installed_metadata": relative("skill-package.yaml"),
        "configuration_guidance": configuration_guidance,
        "resources": "\n".join(
            f"- [{member}]({relative(member)})" for member in sorted(destinations)
            if member not in {"SKILL.md", "skill-package.yaml"}
        ),
    }
    if sha256(template_bytes).hexdigest() == _CURRENT_TEMPLATE_SHA256:
        values["metadata_guidance"] = _metadata_guidance(
            metadata_version, knowledge_consumption, tool_support)
    require(template.is_valid() and set(template.get_identifiers()) == values.keys(),
            "Claude v2 template placeholders differ from its authenticated contract")
    rendered = template.substitute(values)
    require("src/" not in rendered and ".ai/assets/" not in rendered and ".dev/" not in rendered,
            "Claude v2 projection contains a forbidden source-checkout reference")
    require(re.search(r"[A-Za-z]:[\\/]|file://|\\\\", rendered) is None,
            "Claude v2 projection contains an absolute host path")
    for match in re.finditer(r"!?\[[^\]\n]*\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+[^)]*)?\)", rendered):
        target = urlsplit(unquote(match.group(1).strip("<>")))
        resolved = posixpath.normpath(posixpath.join(directory, target.path))
        require(not target.scheme and not target.netloc and not target.query
                and not target.fragment and resolved in destinations.values(),
                "Claude v2 projection link must resolve to a selected installed member")
    return destination, rendered.encode("utf-8")
