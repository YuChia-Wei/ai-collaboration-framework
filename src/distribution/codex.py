"""Generate a thin Codex entry pointing only at selected installed resources."""

from __future__ import annotations

import json
import posixpath
import re
from string import Template
from urllib.parse import unquote, urlsplit

from .data import require


def project_entry(template_bytes: bytes, package_id: str, package_version: str,
                  description: str, destinations: dict[str, str],
                  *, configuration: dict | None) -> tuple[str, bytes]:
    runtime_name = f"framework-{package_id}"
    destination = f".agents/skills/{runtime_name}/SKILL.md"
    directory = posixpath.dirname(destination)

    def relative(member: str) -> str:
        return posixpath.relpath(destinations[member], directory)

    require(configuration is None or type(configuration) is dict, "configuration must be an object or null")
    require(configuration is None or "kind" not in configuration or configuration["kind"] == "instruction-settings",
            "unknown configuration kind")
    if configuration is None:
        configuration_guidance = (
            "This package declares `configuration: null`. It needs no framework "
            "configuration file or managed record store. Do not resolve or create "
            "either for this package. Obtain only the target inputs required by "
            "the selected operation."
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
            "and operation. This project's selected configuration convention is "
            "`.ai/custom/framework.json`; it remains project-owned and is not "
            "supplied by this entry. Pass any chosen configuration path explicitly "
            "under the installed skill's configuration contract. Do not infer "
            "settings from the current working directory."
        )
    template = Template(template_bytes.decode("utf-8", errors="strict"))
    values = {
        "runtime_name": runtime_name,
        "description": json.dumps(description, ensure_ascii=False),
        "package_identity": f"{package_id}@{package_version}",
        "installed_entrypoint": relative("SKILL.md"),
        "installed_metadata": relative("skill-package.yaml"),
        "configuration_guidance": configuration_guidance,
        "resources": "\n".join(f"- [{member}]({relative(member)})" for member in sorted(destinations)
                                if member not in {"SKILL.md", "skill-package.yaml"}),
    }
    require(template.is_valid() and set(template.get_identifiers()) == values.keys(),
            "Codex template must contain exactly the supported installed-resource placeholders")
    rendered = template.substitute(values)
    require("src/" not in rendered and ".ai/assets/" not in rendered and ".dev/" not in rendered,
            "Codex projection contains a forbidden source-checkout reference; repair the adapter or description")
    require(re.search(r"[A-Za-z]:[\\/]|file://|\\\\", rendered) is None,
            "Codex projection contains an absolute host path")
    # Validate the template's literal links too, not only substituted resources.
    for match in re.finditer(r"!?\[[^\]\n]*\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+[^)]*)?\)", rendered):
        target = urlsplit(unquote(match.group(1).strip("<>")))
        resolved = posixpath.normpath(posixpath.join(directory, target.path))
        require(not target.scheme and not target.netloc and not target.query
                and resolved in destinations.values(),
                "Codex projection link must resolve to a selected installed resource")
    return destination, rendered.encode("utf-8")

_CURRENT_TEMPLATE_SHA256 = "d2f9853008c47add13711fc4474134e0e7f2d9b656115d8bd50599654de82119"
_V2_TEMPLATE_SHA256 = frozenset((_CURRENT_TEMPLATE_SHA256, "68b0d2718e3b8db008ac5d8f29696b6a37e0c07da761ffdc56fc910cd0065af4", "786fba6b9ed3eaba711d39d2366d39ccfbfe4a5f2a39947256ceab7ed37fd4f6"))


def _metadata_guidance(metadata_version: int, knowledge_consumption: bool,
                       tool_support: bool) -> str:
    require(type(metadata_version) is int and metadata_version in range(1, 6),
            "current skill entry requires metadata_version 1 through 5")
    require(type(knowledge_consumption) is bool and type(tool_support) is bool,
            "entry capability flags must be booleans")
    require(not knowledge_consumption or metadata_version >= 4,
            "knowledge consumption requires metadata version 4 or 5")
    require(not tool_support or metadata_version == 5,
            "tool support closure requires metadata version 5")
    blocks = [
        ("Use the declared tool interface for the selected operation."
         if metadata_version <= 2 else
         "For the selected operation, read its declared instructions when "
         "`execution: instruction`; use its declared tool when `execution: tool`."),
        "Apply runtime requirements to their declared `for_operations`; an "
        "unavailable requirement leaves those operations unavailable.",
    ]
    if knowledge_consumption:
        blocks.append("Follow the installed skill's `knowledge_consumption` "
                      "allowlist and selected binding for exact package versions, "
                      "operations and resources. An optional missing package or "
                      "resource makes its named coverage unavailable. Required "
                      "dependencies must be present before use.")
    if tool_support:
        blocks.append("Keep each declared `support_files` member with its tool "
                      "entrypoint. Resolve executable modules from that installed "
                      "closure, never ambient paths or a source checkout.")
    return "\n\n".join(blocks)


def project_entry_v2(template_bytes: bytes, package_id: str, package_version: str,
                     description: str, destinations: dict[str, str],
                     *, configuration: dict | None, skill_naming: str = "original",
                     configuration_path: str = ".ai/custom/framework.json",
                     metadata_version: int | None = None, knowledge_consumption: bool = False,
                     tool_support: bool = False) -> tuple[str, bytes]:
    """Render a selected skill, preserving authenticated historical templates."""
    from hashlib import sha256
    from .data import identifier, path, string, version

    require(type(template_bytes) is bytes
            and sha256(template_bytes).hexdigest() in _V2_TEMPLATE_SHA256,
            "Codex v2 renderer requires its exact v2 template")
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
            "Codex v2 destinations must contain only the selected skill's installed members")
    require(len(set(destinations.values())) == len(destinations),
            "Codex v2 destinations must be unique")

    from .data import runtime_skill_name
    runtime_name = runtime_skill_name(package_id, skill_naming)
    destination = f".agents/skills/{runtime_name}/SKILL.md"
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
            "Codex v2 template placeholders differ from its authenticated contract")
    rendered = template.substitute(values)
    require("src/" not in rendered and ".ai/assets/" not in rendered and ".dev/" not in rendered,
            "Codex v2 projection contains a forbidden source-checkout reference")
    require(re.search(r"[A-Za-z]:[\\/]|file://|\\\\", rendered) is None,
            "Codex v2 projection contains an absolute host path")
    for match in re.finditer(r"!?\[[^\]\n]*\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+[^)]*)?\)", rendered):
        target = urlsplit(unquote(match.group(1).strip("<>")))
        resolved = posixpath.normpath(posixpath.join(directory, target.path))
        require(not target.scheme and not target.netloc and not target.query
                and not target.fragment and resolved in destinations.values(),
                "Codex v2 projection link must resolve to a selected installed member")
    return destination, rendered.encode("utf-8")
