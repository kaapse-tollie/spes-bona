#!/usr/bin/env python3
"""Synchronize CMF and run Spes Bona's repository validation suite."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from typing import Iterable
import zlib


ROOT = Path(__file__).resolve().parents[1]
CMF_ID = "com.github.Victoria-3-Modding-Co-op.Community-Mod-Framework"
CMF_PINNED_VERSION = "1.68.2"
DEFAULT_CMF_ROOT = ROOT.parent / "Community Mod Framework"
TEXT_ROOTS = ("common", "events", "localization", "map_data")
TRIGGER_EVENT_RE = re.compile(r"\btrigger_event\s*=\s*\{")
EVENT_ID_RE = re.compile(r"\bid\s*=\s*([A-Za-z0-9_.:-]+)")
TIMING_RE = re.compile(r"\b(days|months|years)\s*=\s*([^\s}]+)")
LOC_KEY_RE = re.compile(
    r"^[ \t]*(?!l_english:)([^#\s:][^:\r\n]*):\d*(?:[ \t]|$)", re.MULTILINE
)
LOC_REFERENCE_RE = re.compile(
    r"\b(?:title|desc|text)\s*=\s*((?:sb_|je_sb_|decision_sb_|concept_sb_|dp_sb_|state_trait_sb_|law_sb_)[A-Za-z0-9_.-]+)"
)
STATE_RE = re.compile(r"^(STATE_[A-Z0-9_]+)\s*=\s*\{", re.MULTILINE)
PROVINCE_RE = re.compile(r"x[0-9A-Fa-f]{6}")
HUB_RE = re.compile(r'^\s*(city|port|farm|mine|wood)\s*=\s*"(x[0-9A-Fa-f]{6})"', re.MULTILINE)
STATE_ID_RE = re.compile(r"\bid\s*=\s*(\d+)")
TERRAIN_RE = re.compile(r'^\s*(x[0-9A-Fa-f]{6})\s*=\s*"([^"]+)"', re.MULTILINE)
LOCATOR_INSTANCE_RE = re.compile(
    r"\{\s*id=(\d+)\s*position=\{\s*([-0-9.]+)\s+[-0-9.]+\s+([-0-9.]+)\s*\}",
    re.DOTALL,
)
REVIEW_MARKER_RE = re.compile(r"^\s*#\s*###\s+(?:\(DP\)\s+)?(TO REVIEW|REVIEWED)\s+###\s*$")
GENERAL_REVIEW_MARKER = "# TO REVIEW (non-event/JE keys)"
REVIEW_QUEUE_ROW_RE = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|", re.MULTILINE)
LOC_LINE_KEY_RE = re.compile(r"^[ \t]*(?!l_english:)([^#\s:][^:\r\n]*):\d*(?:[ \t]|$)")
EVENT_LOC_NAMESPACE_RE = re.compile(
    r"^([A-Za-z0-9_]+\.\d+)(?:\.[A-Za-z0-9_-]+)*$"
)
SCRIPT_EVENT_RE = re.compile(
    r"^[ \t]*([A-Za-z0-9_]+\.\d+)[ \t]*=[ \t]*\{", re.MULTILINE
)
JOURNAL_ENTRY_RE = re.compile(
    r"^[ \t]*(?:(?:REPLACE|TRY_REPLACE|REPLACE_OR_CREATE):)?(je_[A-Za-z0-9_]+)\s*=\s*\{",
    re.MULTILINE,
)
TOP_LEVEL_OBJECT_RE = re.compile(r"^([A-Za-z0-9_]+)\s*=\s*\{", re.MULTILINE)
HARD_REPLACE_RE = re.compile(
    r"^[ \t]*(REPLACE|TRY_REPLACE|REPLACE_OR_CREATE):([^\s=]+)\s*=\s*\{", re.MULTILINE
)
SB_SYMBOL_RE = re.compile(r"\bsb_[A-Za-z0-9_.]+\b")
SB_DEFINITION_RE = re.compile(
    r"^(?:(?:REPLACE|TRY_REPLACE|REPLACE_OR_CREATE):)?(sb_[A-Za-z0-9_]+)\s*=\s*\{",
    re.MULTILINE,
)
JOURNAL_FIELD_RE = re.compile(
    r'(?<![\w.:-])(?:(group|context)\s*=\s*"?([\w.:-]+)"?|is_shown_when_inactive\s*=\s*\{)'
)
JOURNAL_TOKEN_RE = re.compile(
    r'"(?:\\.|[^"\\])*"|(?<![\w.:-])add_contextless_journal_entry\s*=\s*"?(?P<global_je>[\w.:-]+)"?'
    r"|(?:(?<![\w.:-])(?P<key>[\w.:-]+)\s*\??=\s*)?\{|\}"
)
JOURNAL_TYPE_RE = re.compile(r'(?<![\w.:-])type\s*=\s*"?([\w.:-]+)"?')
EXPECTED_DEFERRED_GATES = {"BC-20", "BC-22", "CP-07", "SUP-05", "QUAL-09"}


@dataclass
class Check:
    name: str
    status: str
    detail: str = ""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_safe_relative_path(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    path = Path(value)
    return not (
        path.is_absolute()
        or ".." in path.parts
        or value.startswith(("/", "\\"))
        or re.match(r"^[A-Za-z]:[\\/]", value)
    )


def extract_braced(text: str, start: int) -> str:
    opening = text.find("{", start)
    if opening < 0:
        raise ValueError("missing opening brace")
    depth = 0
    quoted = False
    escaped = False
    commented = False
    for index in range(opening, len(text)):
        char = text[index]
        if commented:
            if char == "\n":
                commented = False
            continue
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
            continue
        if char == "#":
            commented = True
        elif char == '"':
            quoted = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    raise ValueError("unclosed braced object")


def top_level_matches(pattern: re.Pattern[str], text: str) -> list[re.Match[str]]:
    """Return regex matches at script brace depth zero, ignoring comments/quotes."""
    matches = list(pattern.finditer(text))
    starts = {match.start(): match for match in matches}
    result: list[re.Match[str]] = []
    depth = 0
    quoted = False
    escaped = False
    commented = False
    for index, char in enumerate(text):
        match = starts.get(index)
        if match is not None and depth == 0 and not quoted and not commented:
            result.append(match)
        if commented:
            if char == "\n":
                commented = False
            continue
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
            continue
        if char == "#":
            commented = True
        elif char == '"':
            quoted = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth = max(0, depth - 1)
    return result


def mask_script_comments(text: str) -> str:
    """Mask comments without moving offsets used in diagnostics."""
    output = list(text)
    quoted = False
    escaped = False
    commented = False
    for index, char in enumerate(text):
        if commented:
            if char == "\n":
                commented = False
            else:
                output[index] = " "
            continue
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
            continue
        if char == "#":
            commented = True
            output[index] = " "
        elif char == '"':
            quoted = True
    return "".join(output)


def contextless_journal_groups(root: Path, cmf_root: Path | None, game_root: Path | None) -> set[str]:
    """Include known defaults even when the installed group files are inaccessible."""
    groups = {
        "je_group_global_international_situations",
        "je_group_iberia",
        "je_group_com_contextless_hidden",
    }
    if game_root is None:
        try:
            game_root = find_game_root(None)
        except OSError:
            pass
    header = re.compile(
        r"^[ \t]*(?:(?:REPLACE|TRY_REPLACE|REPLACE_OR_CREATE):)?([\w.-]+)\s*=\s*\{", re.MULTILINE
    )
    for base in (root, cmf_root or DEFAULT_CMF_ROOT, game_root):
        if base is None:
            continue
        try:
            paths = list((base / "common/journal_entry_groups").glob("*.txt"))
        except OSError:
            continue
        for path in paths:
            try:
                source = mask_script_comments(path.read_text(encoding="utf-8-sig", errors="ignore"))
            except OSError:
                continue
            for match in top_level_matches(header, source):
                body = extract_braced(source, match.end() - 1)[1:-1]
                fields = top_level_matches(JOURNAL_FIELD_RE, body)
                if any(field[1] == "context" and field[2] == "none" for field in fields):
                    groups.add(match[1])
    return groups


def journal_exclusions(limit: str) -> Iterable[tuple[str, str]]:
    """Only mandatory tests on the current recipient can authorise reopening."""
    branch = re.compile(r"(?<![\w.:-])(NOT|NOR|AND|hidden_trigger)\s*=\s*\{")
    test = re.compile(r'(?<![\w.:-])(has_journal_entry|has_inactive_journal_entry)\s*=\s*"?([\w.:-]+)"?')
    for match in top_level_matches(branch, limit):
        body = extract_braced(limit, match.end() - 1)[1:-1]
        if match[1] in ("NOT", "NOR"):
            for check in top_level_matches(test, body):
                yield check[1], check[2]
        else:
            yield from journal_exclusions(body)


def journal_additions(source: str) -> Iterable[tuple[int, str, bool, bool]]:
    """Yield offset, target, contextless form and recipient guard from comment-masked script."""
    if "add_journal_entry" not in source and "add_contextless_journal_entry" not in source:
        return
    stack: list[tuple[str, set[tuple[str, str]]]] = [("", set())]
    for token in JOURNAL_TOKEN_RE.finditer(source):
        if token[0].startswith('"'):
            continue
        if token[0] == "}":
            stack.pop()
            continue
        if token["global_je"]:
            yield token.start(), token["global_je"], True, False
            continue
        key = token["key"] or ""
        parent, guards = stack[-1]
        if key == "add_journal_entry":
            body = extract_braced(source, token.end() - 1)[1:-1]
            for target in top_level_matches(JOURNAL_TYPE_RE, body):
                guarded = {("has_journal_entry", target[1]), ("has_inactive_journal_entry", target[1])} <= guards
                yield token.start(), target[1], False, guarded

        # A new scope (including an iterator) must establish its own exclusions.
        branch = parent == "random_list" and re.fullmatch(r"\d+(?:\.\d+)?", key) is not None
        same_scope = branch or key in (
            "if", "else_if", "else", "while", "hidden_effect", "random", "random_list", "custom_tooltip"
        )
        guards = guards.copy() if same_scope else set()
        iterator = key != "random_list" and key.startswith(("every_", "random_", "ordered_"))
        if branch or iterator or key in ("if", "else_if", "while"):
            # A direct guard governs the whole block, including effects written before it.
            field = "trigger" if branch else "limit"
            body = extract_braced(source, token.end() - 1)[1:-1]
            pattern = re.compile(r"(?<![\w.:-])" + field + r"\s*=\s*\{")
            for match in top_level_matches(pattern, body):
                guards.update(journal_exclusions(extract_braced(body, match.end() - 1)[1:-1]))
        stack.append((key, guards))


def runtime_script_hazards(
    root: Path = ROOT, *, cmf_root: Path | None = None, game_root: Path | None = None
) -> list[str]:
    """Find script forms that parse statically but are rejected by the engine."""
    errors: list[str] = []
    journal_names: set[str] = set()
    contextless_journals: set[str] = set()
    inactive_journals: set[str] = set()
    journal_root = root / "common/journal_entries"
    if journal_root.is_dir():
        contextless_groups = contextless_journal_groups(root, cmf_root, game_root)
        for path in sorted(journal_root.rglob("*.txt")):
            source = mask_script_comments(path.read_text(encoding="utf-8-sig", errors="ignore"))
            for match in top_level_matches(JOURNAL_ENTRY_RE, source):
                name = match.group(1)
                body = extract_braced(source, match.end() - 1)[1:-1]
                fields = top_level_matches(JOURNAL_FIELD_RE, body)
                journal_names.add(name)
                settings = {field[1]: field[2] for field in fields if field[1] is not None}
                context = settings.get("context")
                if context == "none" or (
                    context is None and settings.get("group") in contextless_groups
                ):
                    contextless_journals.add(name)
                    continue
                for field in fields:
                    if field[1] is not None:
                        continue
                    inactive_journals.add(name)
                    inactive = extract_braced(body, field.end() - 1)[1:-1]
                    if re.fullmatch(r"\s*always\s*=\s*no\s*", inactive):
                        line = source.count("\n", 0, match.end() + field.start()) + 1
                        errors.append(
                            f"{path.relative_to(root).as_posix()}:{line}: country journal {name} "
                            "cannot activate with is_shown_when_inactive = { always = no }"
                        )

    for base in ("common", "events"):
        base_path = root / base
        if not base_path.is_dir():
            continue
        for path in sorted(base_path.rglob("*.txt")):
            source = path.read_text(encoding="utf-8-sig", errors="ignore")
            masked = mask_script_comments(source)
            relative = path.relative_to(root).as_posix()
            for match in re.finditer(r"\brelations:c:[A-Za-z0-9_]+\b", masked):
                line = masked.count("\n", 0, match.start()) + 1
                errors.append(f'{relative}:{line}: invalid {match.group()} (use "relations(c:TAG)")')
            if relative.startswith("common/scripted_effects/"):
                for object_match in top_level_matches(TOP_LEVEL_OBJECT_RE, masked):
                    block = extract_braced(masked, object_match.start())
                    delta_variables = set(
                        re.findall(r"\bname\s*=\s*([A-Za-z0-9_]+_delta_var)\b", block)
                    )
                    for variable in sorted(delta_variables):
                        changed = False
                        for change_match in re.finditer(
                            r"\bchange_variable\s*=\s*\{", block
                        ):
                            change_block = extract_braced(block, change_match.start())
                            if re.search(
                                rf"\bname\s*=\s*{re.escape(variable)}\b",
                                change_block,
                            ):
                                changed = True
                                break
                        compares_with_zero = re.search(
                            rf"(?<![A-Za-z0-9_])(?:[A-Za-z0-9_.:]+\.)?"
                            rf"var:{re.escape(variable)}\s*(?:<=|>=|!=|=|<|>)\s*"
                            r"0(?:\.0+)?\b",
                            block,
                        )
                        if changed and compares_with_zero:
                            line = masked.count("\n", 0, object_match.start()) + 1
                            errors.append(
                                f"{relative}:{line}: arithmetic delta variable {variable} "
                                "is compared after it can collapse to an unset zero value"
                            )
                        if not re.search(
                            rf"\bremove_variable\s*=\s*{re.escape(variable)}\b",
                            block,
                        ):
                            line = masked.count("\n", 0, object_match.start()) + 1
                            errors.append(
                                f"{relative}:{line}: temporary delta variable {variable} "
                                "is not removed by its scripted effect"
                            )

            for match in re.finditer(r"\bcreate_building\s*=\s*\{", masked):
                block = extract_braced(masked, match.start())
                body = block[block.index("{") + 1:-1]
                if not top_level_matches(re.compile(r"\b(?:level|add_ownership)\s*="), body):
                    line = masked.count("\n", 0, match.start()) + 1
                    errors.append(f"{relative}:{line}: create_building requires level or add_ownership")

            for offset, target, contextless, guarded in journal_additions(masked):
                line = masked.count("\n", 0, offset) + 1
                if contextless:
                    if target in journal_names and target not in contextless_journals:
                        errors.append(
                            f"{relative}:{line}: country journal {target} cannot use "
                            "add_contextless_journal_entry"
                        )
                elif target in contextless_journals:
                    errors.append(
                        f"{relative}:{line}: contextless journal {target} must use "
                        "add_contextless_journal_entry"
                    )
                elif target in inactive_journals and not guarded:
                    errors.append(
                        f"{relative}:{line}: add_journal_entry for country journal {target} with "
                        f"is_shown_when_inactive requires both has_journal_entry = {target} and "
                        f"has_inactive_journal_entry = {target} to be excluded in the recipient's limit or trigger"
                    )
    return errors


def check_runtime_script_contracts(*, cmf_root: Path | None = None, game_root: Path | None = None) -> Check:
    errors = runtime_script_hazards(cmf_root=cmf_root, game_root=game_root)
    return Check(
        "runtime script contracts",
        "FAIL" if errors else "PASS",
        "; ".join(errors or ["no known engine-rejected script forms"]),
    )


def normalize_event_block(block: str) -> str:
    return " ".join(block.split())


def iter_delayed_dispatches(root: Path = ROOT) -> Iterable[tuple[str, str, tuple[tuple[str, str], ...], str]]:
    for base in ("common", "events"):
        for path in sorted((root / base).rglob("*.txt")):
            text = mask_script_comments(path.read_text(encoding="utf-8-sig", errors="ignore"))
            for match in TRIGGER_EVENT_RE.finditer(text):
                block = extract_braced(text, match.start())
                timings = tuple(TIMING_RE.findall(block))
                if not timings:
                    continue
                event_match = EVENT_ID_RE.search(block)
                if event_match is None:
                    continue
                popup_match = re.search(r"\bpopup\s*=\s*(yes|no)", block)
                yield (
                    path.relative_to(root).as_posix(),
                    event_match.group(1),
                    timings,
                    popup_match.group(1) if popup_match else "default",
                )


def delayed_inventory(dispatches: Iterable[tuple[str, str, tuple[tuple[str, str], ...], str]]) -> tuple[int, str, set[str]]:
    rows = list(dispatches)
    fingerprints = [
        "|".join((path, event_id, ",".join(f"{kind}={value}" for kind, value in timing), popup))
        for path, event_id, timing, popup in rows
    ]
    digest = hashlib.sha256("\n".join(sorted(fingerprints)).encode("utf-8")).hexdigest()
    return len(rows), digest, {event_id for _, event_id, _, _ in rows}


def check_delayed_lifecycle() -> Check:
    manifest_path = ROOT / "tools/delayed_event_lifecycle_manifest.json"
    if not manifest_path.is_file():
        return Check("delayed-event lifecycle", "FAIL", "manifest is missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    count, digest, destinations = delayed_inventory(iter_delayed_dispatches())
    expected = manifest.get("inventory", {})
    errors: list[str] = []
    if expected.get("dispatch_count") != count:
        errors.append(f"dispatch count {count}, expected {expected.get('dispatch_count')}")
    if expected.get("sha256") != digest:
        errors.append(f"inventory hash {digest}, expected {expected.get('sha256')}")

    registered: set[str] = set()
    for route in manifest.get("routes", []):
        classification = route.get("classification")
        if classification not in {"interactive", "pending-state", "mechanical-finalizer", "narrative"}:
            errors.append(f"{route.get('name', '<unnamed>')}: invalid classification")
        event_ids = set(route.get("event_ids", []))
        overlap = registered & event_ids
        if overlap:
            errors.append(f"duplicate route registration: {', '.join(sorted(overlap))}")
        registered.update(event_ids)
        if not str(route.get("rationale", "")).strip():
            errors.append(f"{route.get('name', '<unnamed>')}: missing rationale")
        if classification in {"interactive", "pending-state"}:
            for field in (
                "lease_marker",
                "destination_revalidation",
                "cancellation_handling",
                "idempotent_outcome",
                "centralized_cleanup",
            ):
                if not str(route.get(field, "")).strip():
                    errors.append(f"{route.get('name', '<unnamed>')}: missing {field}")
    if destinations - registered:
        errors.append("unclassified destinations: " + ", ".join(sorted(destinations - registered)))
    if registered - destinations:
        errors.append("stale destinations: " + ", ".join(sorted(registered - destinations)))
    return Check("delayed-event lifecycle", "FAIL" if errors else "PASS", "; ".join(errors))


def parse_state_blocks(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8-sig")
    return {match.group(1): extract_braced(text, match.start()) for match in STATE_RE.finditer(text)}


def object_values(block: str, key: str) -> set[str]:
    match = re.search(rf"\b{re.escape(key)}\s*=\s*\{{", block)
    if match is None:
        return set()
    return {province.upper().replace("X", "x", 1) for province in PROVINCE_RE.findall(extract_braced(block, match.start()))}


def connected_components(nodes: set[str], adjacency: dict[str, list[str]]) -> list[set[str]]:
    remaining = set(nodes)
    components: list[set[str]] = []
    while remaining:
        start = min(remaining)
        component = {start}
        stack = [start]
        remaining.remove(start)
        while stack:
            current = stack.pop()
            for neighbor in adjacency.get(current, []):
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    component.add(neighbor)
                    stack.append(neighbor)
        components.append(component)
    return components


def decode_rgb_png(
    path: Path, sample_points: set[tuple[int, int]]
) -> tuple[int, int, set[str], dict[tuple[int, int], str]]:
    payload = path.read_bytes()
    if payload[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")

    offset = 8
    compressed = bytearray()
    width = height = bit_depth = color_type = interlace = None
    while offset < len(payload):
        length = struct.unpack(">I", payload[offset : offset + 4])[0]
        chunk_type = payload[offset + 4 : offset + 8]
        chunk = payload[offset + 8 : offset + 8 + length]
        offset += length + 12
        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
        elif chunk_type == b"IDAT":
            compressed.extend(chunk)
        elif chunk_type == b"IEND":
            break

    if (bit_depth, color_type, interlace) != (8, 2, 0):
        raise ValueError(
            f"unsupported PNG format: depth={bit_depth}, color={color_type}, interlace={interlace}"
        )
    assert width is not None and height is not None

    raw = zlib.decompress(bytes(compressed))
    bytes_per_pixel = 3
    stride = width * bytes_per_pixel
    cursor = 0
    previous = bytearray(stride)
    colors: set[str] = set()
    samples: dict[tuple[int, int], str] = {}
    samples_by_row: dict[int, set[int]] = {}
    for x, y in sample_points:
        samples_by_row.setdefault(y, set()).add(x)

    for y in range(height):
        filter_type = raw[cursor]
        cursor += 1
        current = bytearray(raw[cursor : cursor + stride])
        cursor += stride
        for index in range(stride):
            left = current[index - bytes_per_pixel] if index >= bytes_per_pixel else 0
            above = previous[index]
            upper_left = previous[index - bytes_per_pixel] if index >= bytes_per_pixel else 0
            if filter_type == 1:
                current[index] = (current[index] + left) & 0xFF
            elif filter_type == 2:
                current[index] = (current[index] + above) & 0xFF
            elif filter_type == 3:
                current[index] = (current[index] + ((left + above) // 2)) & 0xFF
            elif filter_type == 4:
                estimate = left + above - upper_left
                left_distance = abs(estimate - left)
                above_distance = abs(estimate - above)
                upper_left_distance = abs(estimate - upper_left)
                predictor = (
                    left
                    if left_distance <= above_distance and left_distance <= upper_left_distance
                    else above
                    if above_distance <= upper_left_distance
                    else upper_left
                )
                current[index] = (current[index] + predictor) & 0xFF
            elif filter_type != 0:
                raise ValueError(f"unsupported PNG filter {filter_type}")

        for index in range(0, stride, bytes_per_pixel):
            colors.add(f"x{current[index]:02X}{current[index + 1]:02X}{current[index + 2]:02X}")
        for x in samples_by_row.get(y, ()):
            index = x * bytes_per_pixel
            samples[(x, y)] = f"x{current[index]:02X}{current[index + 1]:02X}{current[index + 2]:02X}"
        previous = current

    return width, height, colors, samples


def parse_locator_instances(path: Path) -> tuple[dict[int, tuple[float, float]], list[int]]:
    instances: dict[int, tuple[float, float]] = {}
    duplicates: list[int] = []
    text = path.read_text(encoding="utf-8-sig")
    for match in LOCATOR_INSTANCE_RE.finditer(text):
        identifier = int(match.group(1))
        if identifier in instances:
            duplicates.append(identifier)
        instances[identifier] = (float(match.group(2)), float(match.group(3)))
    return instances, duplicates


def check_map_data() -> Check:
    manifest_path = ROOT / "tools/map_connectivity_manifest.json"
    if not manifest_path.is_file():
        return Check("map data", "FAIL", "connectivity manifest is missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    state_path = ROOT / manifest["state_region_file"]
    blocks = parse_state_blocks(state_path)
    errors: list[str] = []
    if not state_path.read_bytes().startswith(b"\xef\xbb\xbf"):
        errors.append("state-region script requires a UTF-8 BOM")
    province_map = ROOT / manifest["province_map"]
    if sha256(province_map) != manifest["province_map_sha256"]:
        errors.append("province raster hash changed; regenerate and review adjacency")

    province_owner: dict[str, str] = {}
    state_ids: dict[str, int] = {}
    for state, block in blocks.items():
        identifier = STATE_ID_RE.search(block)
        if identifier is None:
            errors.append(f"{state} has no state id")
        else:
            state_ids[state] = int(identifier.group(1))
        provinces = object_values(block, "provinces")
        impassable = object_values(block, "impassable")
        for province in provinces:
            if province in province_owner:
                errors.append(f"{province} belongs to both {province_owner[province]} and {state}")
            province_owner[province] = state
        for hub_type, hub in HUB_RE.findall(block):
            hub = hub.upper().replace("X", "x", 1)
            if hub not in provinces:
                errors.append(f"{state} {hub_type} {hub} is outside its province list")
            if hub in impassable:
                errors.append(f"{state} {hub_type} {hub} is impassable")

    duplicate_state_ids = sorted(
        identifier
        for identifier in set(state_ids.values())
        if list(state_ids.values()).count(identifier) > 1
    )
    if duplicate_state_ids:
        errors.append("duplicate state ids: " + ", ".join(map(str, duplicate_state_ids)))

    terrain_path = ROOT / manifest["terrain_file"]
    # This generated table uses a different reader from state-region scripts.
    # Match the native 1.15 table, whose first terrain entry has no BOM prefix.
    if terrain_path.read_bytes().startswith(b"\xef\xbb\xbf"):
        errors.append("generated province terrain table must match native BOM-free encoding")
    terrain_records: dict[str, str] = {}
    duplicate_terrain: set[str] = set()
    for province, terrain in TERRAIN_RE.findall(terrain_path.read_text(encoding="utf-8-sig")):
        province = province.upper().replace("X", "x", 1)
        if province in terrain_records:
            duplicate_terrain.add(province)
        terrain_records[province] = terrain
    if duplicate_terrain:
        errors.append("duplicate terrain records: " + ", ".join(sorted(duplicate_terrain)))
    missing_terrain = sorted(set(province_owner) - set(terrain_records))
    if missing_terrain:
        errors.append("state provinces missing terrain: " + ", ".join(missing_terrain))

    locator_instances: dict[str, dict[int, tuple[float, float]]] = {}
    sample_points: set[tuple[int, int]] = set()
    for kind, relative_path in manifest.get("locator_files", {}).items():
        locator_path = ROOT / relative_path
        instances, duplicates = parse_locator_instances(locator_path)
        locator_instances[kind] = instances
        if duplicates:
            errors.append(
                f"{kind} locator has duplicate ids: " + ", ".join(map(str, sorted(set(duplicates))))
            )

    pending_samples: list[tuple[str, str, int, str, tuple[int, int]]] = []
    raster_height = manifest.get("province_map_height", 3616)
    for sample in manifest.get("locator_samples", []):
        state = sample["state"]
        kind = sample["kind"]
        identifier = state_ids.get(state)
        block = blocks.get(state)
        if identifier is None or block is None:
            errors.append(f"locator sample references unknown state {state}")
            continue
        expected_hubs = {key: value.upper().replace("X", "x", 1) for key, value in HUB_RE.findall(block)}
        expected = expected_hubs.get(kind)
        position = locator_instances.get(kind, {}).get(identifier)
        if expected is None or position is None:
            errors.append(f"{state} has no {kind} hub or locator")
            continue
        x = round(position[0])
        y = raster_height - 1 - round(position[1])
        sample_points.add((x, y))
        pending_samples.append((state, kind, identifier, expected, (x, y)))

    if manifest.get("spline_samples"):
        try:
            from tools import spline_structured_merge, repair_launch_spline
        except ModuleNotFoundError:
            import spline_structured_merge
            import repair_launch_spline
        try:
            spline_model = spline_structured_merge.parse(
                (ROOT / "gfx/map/spline_network/spline_network.splnet").read_bytes()
            )
            repair_launch_spline.validate_link_endpoints(spline_model)
            spline_points = spline_structured_merge.record_map(spline_model.points)
            for state, identifier in state_ids.items():
                naval_anchor = (1 << 23) + identifier * 100
                land_anchor = identifier * 100 + 3
                if naval_anchor in spline_points and land_anchor not in spline_points:
                    errors.append(f"{state} naval anchor {naval_anchor} has no land-port anchor {land_anchor}")
            for sample in manifest["spline_samples"]:
                state, kind, identifier = sample["state"], sample["kind"], sample["anchor"]
                hubs = dict(HUB_RE.findall(blocks[state]))
                position = spline_points[identifier].payload
                coordinate = (round(position[0]), raster_height - 1 - round(position[1]))
                sample_points.add(coordinate)
                pending_samples.append((state, kind + " spline", identifier, hubs[kind], coordinate))
        except (OSError, ValueError, KeyError) as error:
            errors.append(f"invalid spline network: {error}")

    try:
        width, height, raster_colors, raster_samples = decode_rgb_png(province_map, sample_points)
    except (OSError, ValueError, zlib.error) as error:
        errors.append(f"cannot validate province raster: {error}")
        width = height = 0
        raster_colors = set()
        raster_samples = {}
    if height and height != raster_height:
        errors.append(f"province raster height {height}, expected {raster_height}")
    missing_raster = sorted(set(province_owner) - raster_colors)
    if missing_raster:
        errors.append("state provinces missing from raster: " + ", ".join(missing_raster))
    for state, kind, identifier, expected, point in pending_samples:
        x, y = point
        if not (0 <= x < width and 0 <= y < height):
            errors.append(f"{state} {kind} locator {identifier} is outside the raster")
            continue
        actual = raster_samples.get(point)
        if actual != expected:
            errors.append(f"{state} {kind} locator samples {actual}, expected {expected}")

    for relative_path, expected_hash in manifest.get("pinned_files", {}).items():
        pinned = ROOT / relative_path
        if not pinned.is_file():
            errors.append(f"missing pinned map file {relative_path}")
        elif sha256(pinned) != expected_hash:
            errors.append(f"pinned map file changed: {relative_path}")

    for state, contract in manifest.get("states", {}).items():
        block = blocks.get(state)
        if block is None:
            errors.append(f"missing state block {state}")
            continue
        provinces = object_values(block, "provinces")
        impassable = object_values(block, "impassable")
        adjacency = contract.get("adjacency", {})
        if set(adjacency) != provinces:
            errors.append(f"{state} adjacency keys do not match current province membership")
            continue
        passable = provinces - impassable
        components = connected_components(passable, adjacency)
        hubs = {hub.upper().replace("X", "x", 1) for _, hub in HUB_RE.findall(block)}
        main = next((component for component in components if component & hubs), max(components, key=len))
        isolated = sorted((sorted(component) for component in components if component is not main))
        allowed = sorted(sorted(component) for component in contract.get("allowed_isolated_components", []))
        if isolated != allowed:
            errors.append(f"{state} isolated components {isolated}, expected {allowed}")
    return Check("map data", "FAIL" if errors else "PASS", "; ".join(errors))


def source_journal_entry_ids(root: Path = ROOT) -> set[str]:
    """Return journal-entry IDs defined by this mod, including replacement objects."""
    journal_entries = root / "common/journal_entries"
    identifiers: set[str] = set()
    for path in sorted(journal_entries.rglob("*.txt")):
        text = path.read_text(encoding="utf-8-sig", errors="ignore")
        identifiers.update(
            match.group(1) for match in top_level_matches(JOURNAL_ENTRY_RE, mask_script_comments(text))
        )
    return identifiers


def resolve_localization_namespace(
    key: str,
    journal_entry_ids: Iterable[str],
) -> tuple[str, str] | None:
    """Resolve an exact event or source-defined journal-entry localization key."""
    event = EVENT_LOC_NAMESPACE_RE.fullmatch(key)
    if event is not None:
        return "event", event.group(1)

    matching_journal_entries = [
        identifier
        for identifier in journal_entry_ids
        if key == identifier
        or (
            key.startswith(f"{identifier}_")
            and len(key) > len(identifier) + 1
        )
    ]
    if not matching_journal_entries:
        return None
    identifier = max(matching_journal_entries, key=lambda item: (len(item), item))
    return "journal_entry", identifier


def localization_review_classifications(
    text: str,
    journal_entry_ids: Iterable[str],
) -> list[tuple[str, str, str, int]]:
    """Bind each review marker to the namespace of its first following key, if any."""
    identifiers = tuple(journal_entry_ids)
    classifications: list[tuple[str, str, str, int]] = []
    lines = text.splitlines()
    for index, line in enumerate(lines):
        marker = REVIEW_MARKER_RE.match(line)
        if marker is None:
            continue
        for following in lines[index + 1 :]:
            key_match = LOC_LINE_KEY_RE.match(following)
            if key_match is None:
                continue
            key = key_match.group(1).strip()
            namespace = resolve_localization_namespace(key, identifiers)
            if namespace is not None:
                kind, identifier = namespace
                classifications.append((kind, identifier, marker.group(1), index + 1))
            # An unrelated first key is a boundary. Never scan through it.
            break
    return classifications


def reviewed_localization_digest(
    path: Path,
    kind: str,
    namespace: str,
    journal_entry_ids: Iterable[str],
) -> tuple[str, int, int]:
    """Hash the exact UTF-8 definition lines belonging to one reviewed namespace."""
    selected: list[str] = []
    for line in path.read_text(encoding="utf-8-sig").splitlines(keepends=True):
        key_match = LOC_LINE_KEY_RE.match(line.rstrip("\r\n"))
        if key_match is None:
            continue
        resolved = resolve_localization_namespace(key_match.group(1).strip(), journal_entry_ids)
        if resolved == (kind, namespace):
            selected.append(line)
    payload = "".join(selected).encode("utf-8")
    return hashlib.sha256(payload).hexdigest(), len(payload), len(selected)


def reviewed_localization_baseline_errors(
    journal_entry_ids: Iterable[str],
    classifications: dict[tuple[str, str], list[tuple[str, Path, int]]],
) -> list[str]:
    fixture_path = ROOT / "tools/reviewed_localization_baseline.json"
    if not fixture_path.is_file():
        return ["reviewed localization baseline fixture is missing"]
    try:
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"reviewed localization baseline fixture is invalid: {exc}"]
    if fixture.get("schema_version") != 1:
        return ["reviewed localization baseline schema_version must be 1"]

    expected: dict[tuple[str, str, str], dict] = {}
    errors: list[str] = []
    for entry in fixture.get("namespaces", []):
        identity = (str(entry.get("kind", "")), str(entry.get("namespace", "")), str(entry.get("path", "")))
        if not all(identity):
            errors.append("reviewed localization baseline has an empty identity")
            continue
        if identity in expected:
            errors.append(f"duplicate reviewed localization baseline identity: {identity}")
        expected[identity] = entry

    actual = {
        (kind, namespace, path.relative_to(ROOT).as_posix())
        for (kind, namespace), rows in classifications.items()
        for status, path, _line in rows
        if status == "REVIEWED"
    }
    for identity in sorted(actual - set(expected)):
        errors.append(f"reviewed localization namespace missing from baseline: {identity}")
    for identity in sorted(set(expected) - actual):
        errors.append(f"stale reviewed localization baseline namespace: {identity}")
    for identity in sorted(actual & set(expected)):
        kind, namespace, relative = identity
        digest, byte_count, line_count = reviewed_localization_digest(
            ROOT / relative, kind, namespace, journal_entry_ids
        )
        entry = expected[identity]
        if digest != entry.get("sha256"):
            errors.append(f"reviewed localization prose drift: {relative}:{namespace}")
        if byte_count != entry.get("bytes") or line_count != entry.get("key_lines"):
            errors.append(f"reviewed localization size drift: {relative}:{namespace}")
    return errors


def review_classification_errors(
    classifications: dict[tuple[str, str], list[tuple[str, Path, int]]],
    localized_events: Iterable[str],
    localized_journal_entries: Iterable[str],
) -> list[str]:
    """Require exactly one marker classification per localized event and JE."""
    errors: list[str] = []
    required = (
        ("event", localized_events),
        ("journal_entry", localized_journal_entries),
    )
    for kind, identifiers in required:
        for identifier in sorted(identifiers):
            entries = classifications.get((kind, identifier), [])
            if len(entries) != 1:
                errors.append(
                    f"{identifier}: expected one review classification, "
                    f"found {len(entries)}"
                )
    for (_, identifier), entries in sorted(classifications.items()):
        if len(entries) != 1:
            errors.append(f"{identifier}: duplicate review classifications")
    return errors


def general_localization_review_keys(text: str) -> set[str]:
    """Return keys in contiguous plain non-event/JE review groups."""
    keys: set[str] = set()
    active = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped == GENERAL_REVIEW_MARKER:
            active = True
            continue
        if not active:
            continue
        if not stripped or stripped.startswith("#"):
            active = False
            continue
        match = LOC_LINE_KEY_RE.match(line)
        if match is None:
            active = False
            continue
        key = match.group(1).strip()
        if key != "l_english":
            keys.add(key)
    return keys


def general_review_namespace_violations(
    keys: Iterable[str],
    journal_entry_ids: Iterable[str],
) -> list[tuple[str, str, str]]:
    """Return plain-group keys that improperly belong to an event or source JE."""
    violations: list[tuple[str, str, str]] = []
    identifiers = tuple(journal_entry_ids)
    for key in sorted(keys):
        namespace = resolve_localization_namespace(key, identifiers)
        if namespace is not None:
            kind, identifier = namespace
            violations.append((key, kind, identifier))
    return violations


def localization_review_queue_errors(
    definitions: dict[str, Path],
    marked_pairs: set[tuple[str, str]],
    root: Path = ROOT,
) -> list[str]:
    """Require a one-to-one queue row for every plain general-localisation marker key."""
    errors: list[str] = []
    queue_path = root / "Docs/localisation_review_queue.md"
    if not queue_path.is_file():
        return ["missing Docs/localisation_review_queue.md"]
    text = queue_path.read_text(encoding="utf-8")
    rows = REVIEW_QUEUE_ROW_RE.findall(text)
    queued_pairs: set[tuple[str, str]] = set()
    for relative, key in rows:
        identity = (relative, key)
        if identity in queued_pairs:
            errors.append(f"duplicate localisation review-queue row: {relative}:{key}")
            continue
        queued_pairs.add(identity)
        path = root / relative
        if not path.is_file():
            errors.append(f"localisation review-queue file is missing: {relative}")
        elif definitions.get(key) != path:
            errors.append(
                f"localisation review-queue key is not defined in declared file: {relative}:{key}"
            )
    for relative, key in sorted(marked_pairs - queued_pairs):
        errors.append(f"general localisation key is missing from review queue: {relative}:{key}")
    for relative, key in sorted(queued_pairs - marked_pairs):
        errors.append(f"dangling localisation review-queue row: {relative}:{key}")
    return errors


def check_localization() -> Check:
    errors: list[str] = []
    definitions: dict[str, Path] = {}
    folded: dict[str, str] = {}
    classifications: dict[tuple[str, str], list[tuple[str, Path, int]]] = {}
    general_review_pairs: set[tuple[str, str]] = set()
    journal_entry_ids = source_journal_entry_ids(ROOT)
    reviewed = 0
    to_review = 0
    for path in sorted((ROOT / "localization/english").rglob("*.yml")):
        data = path.read_bytes()
        if not data.startswith(b"\xef\xbb\xbf"):
            errors.append(f"{path.name}: missing UTF-8 BOM")
        text = data.decode("utf-8-sig")
        relative = path.relative_to(ROOT).as_posix()
        general_keys = general_localization_review_keys(text)
        violations = general_review_namespace_violations(general_keys, journal_entry_ids)
        for key, kind, identifier in violations:
            errors.append(
                f"{path.name}: plain non-event/JE review group contains {kind} "
                f"namespace {identifier}: {key}"
            )
        invalid_keys = {key for key, _, _ in violations}
        general_review_pairs.update(
            (relative, key) for key in general_keys - invalid_keys
        )
        if not text.startswith("l_english:"):
            errors.append(f"{path.name}: invalid language header")
        if data and not data.endswith(b"\n"):
            errors.append(f"{path.name}: missing final newline")
        for line_number, line in enumerate(text.splitlines(), 1):
            if line.rstrip() != line:
                errors.append(f"{path.name}:{line_number}: trailing whitespace")
            if line.startswith("\t"):
                errors.append(f"{path.name}:{line_number}: leading tab")
        for key in LOC_KEY_RE.findall(text):
            key = key.strip()
            if key == "l_english":
                continue
            if key in definitions:
                errors.append(f"duplicate key {key}: {definitions[key].name}, {path.name}")
            definitions[key] = path
            lowered = key.casefold()
            if lowered in folded and folded[lowered] != key:
                errors.append(f"case-insensitive duplicate {folded[lowered]} / {key}")
            folded[lowered] = key

        file_classifications = localization_review_classifications(
            text,
            journal_entry_ids,
        )
        for kind, identifier, status, line_number in file_classifications:
            classifications.setdefault((kind, identifier), []).append(
                (status, path, line_number)
            )
            if status == "REVIEWED":
                reviewed += 1
            else:
                to_review += 1

    errors.extend(localization_review_queue_errors(definitions, general_review_pairs))

    script_events: set[str] = set()
    for path in sorted((ROOT / "events").rglob("*.txt")):
        text = path.read_text(encoding="utf-8-sig", errors="ignore")
        script_events.update(match.group(1) for match in top_level_matches(SCRIPT_EVENT_RE, text))
        for line_number, line in enumerate(text.splitlines(), 1):
            if "### TO REVIEW ###" in line or "### REVIEWED ###" in line:
                errors.append(f"{path.name}:{line_number}: review marker belongs in localization")

    localized_events = {
        event_id for event_id in script_events if f"{event_id}.t" in definitions
    }
    localized_journal_entries: set[str] = set()
    for key in definitions:
        namespace = resolve_localization_namespace(key, journal_entry_ids)
        if namespace is not None and namespace[0] == "journal_entry":
            localized_journal_entries.add(namespace[1])
    errors.extend(
        review_classification_errors(
            classifications,
            localized_events,
            localized_journal_entries,
        )
    )
    errors.extend(reviewed_localization_baseline_errors(journal_entry_ids, classifications))

    allowlist_path = ROOT / "tools/localization_reference_allowlist.json"
    allowlist = set()
    if allowlist_path.is_file():
        allowlist = set(json.loads(allowlist_path.read_text(encoding="utf-8")).get("missing_keys", []))
    references: set[str] = set()
    for base in ("common", "events"):
        for path in (ROOT / base).rglob("*.txt"):
            references.update(LOC_REFERENCE_RE.findall(path.read_text(encoding="utf-8-sig", errors="ignore")))
    missing = references - set(definitions) - allowlist
    stale_allowlist = allowlist - (references - set(definitions))
    if missing:
        errors.append("missing referenced keys: " + ", ".join(sorted(missing)))
    if stale_allowlist:
        errors.append("stale localization allowlist: " + ", ".join(sorted(stale_allowlist)))

    support_key = "sb_griqualand_west.025.oranje_annexation_d"
    support_event = ROOT / "events/sb_griqualand_west_events.txt"
    if support_key not in definitions:
        errors.append(f"missing support key {support_key}")
    elif support_key not in support_event.read_text(encoding="utf-8-sig"):
        errors.append(f"{support_key} is not referenced by its event")

    coverage = f"event/JE review coverage: {reviewed} reviewed, {to_review} to review"
    return Check(
        "localization",
        "FAIL" if errors else "PASS",
        "; ".join(errors + [coverage]),
    )


def check_on_action_router() -> Check:
    router = ROOT / "common/on_actions/sb_on_actions.txt"
    errors: list[str] = []
    text = router.read_text(encoding="utf-8-sig")
    if len(text.splitlines()) > 150:
        errors.append("central router exceeds 150 lines")
    handler_bodies = [match.group(1) for match in top_level_matches(TOP_LEVEL_OBJECT_RE, text) if match.group(1).startswith("sb_")]
    if handler_bodies:
        errors.append("handler bodies remain in central router: " + ", ".join(handler_bodies))

    registered: list[str] = []
    for match in re.finditer(r"\bon_actions\s*=\s*\{", text):
        registered.extend(re.findall(r"\bsb_[A-Za-z0-9_]+\b", extract_braced(text, match.start())))

    definitions: dict[str, list[Path]] = {}
    for path in sorted((ROOT / "common/on_actions").glob("*.txt")):
        if path == router:
            continue
        handler_text = path.read_text(encoding="utf-8-sig", errors="ignore")
        for match in top_level_matches(TOP_LEVEL_OBJECT_RE, handler_text):
            key = match.group(1)
            if key.startswith("sb_"):
                definitions.setdefault(key, []).append(path)

    for handler in sorted(set(registered)):
        paths = definitions.get(handler, [])
        if len(paths) != 1:
            errors.append(f"{handler}: expected one definition, found {len(paths)}")
    duplicates = sorted(key for key, paths in definitions.items() if len(paths) > 1)
    if duplicates:
        errors.append("duplicate handler definitions: " + ", ".join(duplicates))
    return Check("on-action router", "FAIL" if errors else "PASS", "; ".join(errors))


def check_stale_symbols() -> Check:
    forbidden = {
        "sb_bechuanaland_transfer_dual_corridor_to_cap",
        "je_sb_cape_responsible_government_button",
        "sb_bst_cap_transfer_pending_var",
        "sb_bst_cap_transfer_resolved_var",
        "sb_bst_frontier.200",
        "sb_bst_frontier.205",
        # Retired write-only state from the OB1 launch diagnostics (2026-09-05).
        "sb_zululand_direct_british_administration_var",
        "sb_zululand_crown_led_route_var",
        "sb_zululand_defection_usuthu_var",
        "sb_nrp_scripted_frontier_setup_var",
        "sb_griqualand_last_record_claim_target_scope",
        "sb_zululand_boer_patron_scope",
        "sb_bst_annexation_backdown_rejected_var",
        "sb_griqualand_last_record_holder_scope",
        "sb_zululand_boer_aid_delivered_var",
        "sb_nrp_boundary_demand_lapsed_var",
        "sb_nrp_zulu_victory_honored_var",
        "sb_natal_zulu_secession_configuration_failed_var",
        "sb_zululand_exiled_successor_var",
        "sb_zululand_gbr_scope",
        "sb_zulu_generic_war_resolution_recent_var",
        "sb_nrp_greater_concession_var",
        "sb_dinuzulu_ever_created_global_var",
        "sb_zululand_skirmish_usuthu_var",
        # Retired write-only Chiefdoms state from the 1.14.5 launch (2026-10-16).
        "sb_zululand_nal_scope",
        "sb_zululand_zul_scope",
        "sb_zululand_thirteen_chiefdoms_route_var",
    }
    hits: list[str] = []
    for base in TEXT_ROOTS:
        for path in (ROOT / base).rglob("*"):
            if not path.is_file() or path.suffix not in {".txt", ".yml", ".gui"}:
                continue
            text = path.read_text(encoding="utf-8-sig", errors="ignore")
            for symbol in forbidden:
                if symbol in text:
                    hits.append(f"{symbol} in {path.relative_to(ROOT)}")
    return Check("stale symbols", "FAIL" if hits else "PASS", "; ".join(hits))


def check_unused_symbols() -> Check:
    manifest_path = ROOT / "tools/unused_symbol_allowlist.json"
    if not manifest_path.is_file():
        return Check("unused symbols", "FAIL", "allowlist is missing")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    allowed_categories = {"engine-entry-point", "public-api", "save-api", "migration-api", "staged-api"}
    errors: list[str] = []
    allowlist: dict[str, dict] = {}
    for entry in manifest.get("symbols", []):
        symbol = entry.get("symbol")
        if not isinstance(symbol, str) or not symbol:
            errors.append("allowlist entry has no symbol")
            continue
        if symbol in allowlist:
            errors.append(f"duplicate unused-symbol allowlist entry: {symbol}")
        allowlist[symbol] = entry
        if entry.get("category") not in allowed_categories:
            errors.append(f"{symbol}: invalid category {entry.get('category')}")
        if not str(entry.get("definition", "")).strip():
            errors.append(f"{symbol}: missing definition path")
        if not str(entry.get("reason", "")).strip():
            errors.append(f"{symbol}: missing rationale")

    texts: dict[Path, str] = {}
    counts: Counter[str] = Counter()
    for base in ("common", "events", "localization", "gui"):
        for path in sorted((ROOT / base).rglob("*")):
            if not path.is_file() or path.suffix not in {".txt", ".yml", ".gui"}:
                continue
            source = path.read_text(encoding="utf-8-sig", errors="ignore")
            texts[path] = source
            counts.update(SB_SYMBOL_RE.findall(source))
            # A scoped access (scope:sb_country.sb_value) references the value too.
            counts.update(re.findall(r"(?<=\.)(sb_[A-Za-z0-9_]+)\b", source))

    definitions: dict[str, list[str]] = {}
    for path, source in texts.items():
        relative = path.relative_to(ROOT).as_posix()
        for match in top_level_matches(SB_DEFINITION_RE, source):
            symbol = match.group(1)
            definitions.setdefault(symbol, []).append(relative)

    definition_only = {
        symbol: paths
        for symbol, paths in definitions.items()
        if counts[symbol] == 1
    }
    for symbol in sorted(set(definition_only) - set(allowlist)):
        errors.append(f"unclassified definition-only symbol: {symbol} in {definition_only[symbol][0]}")
    for symbol in sorted(set(allowlist) - set(definition_only)):
        errors.append(f"stale unused-symbol allowlist entry: {symbol}")
    for symbol in sorted(set(definition_only) & set(allowlist)):
        expected = allowlist[symbol].get("definition")
        if definition_only[symbol] != [expected]:
            errors.append(
                f"{symbol}: definition path {definition_only[symbol]}, expected {[expected]}"
            )

    detail = f"{len(definition_only)} reviewed definition-only symbols"
    return Check("unused symbols", "FAIL" if errors else "PASS", "; ".join(errors + [detail]))


def check_deferred_release_gates() -> Check:
    manifest_path = ROOT / "tools/deferred_release_gates.json"
    if not manifest_path.is_file():
        return Check("deferred release gates", "FAIL", "manifest is missing")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    if manifest.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    gates: dict[str, dict] = {}
    for gate in manifest.get("gates", []):
        identifier = gate.get("id")
        if not isinstance(identifier, str) or not identifier:
            errors.append("gate has no id")
            continue
        if identifier in gates:
            errors.append(f"duplicate gate {identifier}")
        gates[identifier] = gate
        if gate.get("status") not in {"blocked", "deferred-human", "deferred-content"}:
            errors.append(f"{identifier}: invalid status {gate.get('status')}")
        for field in ("owner", "unblock_condition", "artifact", "acceptance_test"):
            if not str(gate.get(field, "")).strip():
                errors.append(f"{identifier}: missing {field}")

    missing = EXPECTED_DEFERRED_GATES - set(gates)
    extra = set(gates) - EXPECTED_DEFERRED_GATES
    if missing:
        errors.append("missing gates: " + ", ".join(sorted(missing)))
    if extra:
        errors.append("unexpected gates: " + ", ".join(sorted(extra)))
    spline_gate = gates.get("SUP-05", {})
    if spline_gate.get("artifact") != "gfx/map/spline_network/spline_network.splnet":
        errors.append("SUP-05 must identify the runtime-blocked spline asset")
    acceptance = str(spline_gate.get("acceptance_test", ""))
    for token in ("fresh launch", "STATE_NATAL", "STATE_ZULULAND", "travel"):
        if token not in acceptance:
            errors.append(f"SUP-05 acceptance test is missing {token}")
    return Check(
        "deferred release gates",
        "FAIL" if errors else "WARN",
        "; ".join(errors or [f"{len(gates)} unresolved gates: {', '.join(sorted(gates))}"]),
    )


def check_release_invariants() -> Check:
    errors: list[str] = []
    script_paths = [
        path
        for base in ("common", "events", "localization")
        for path in (ROOT / base).rglob("*")
        if path.is_file() and path.suffix in {".txt", ".yml", ".gui"}
    ]
    script_text = "\n".join(
        path.read_text(encoding="utf-8-sig", errors="ignore") for path in script_paths
    )

    for tag in ("XHG", "XHR", "XHT"):
        if re.search(rf"(?<![A-Za-z0-9_]){tag}(?![A-Za-z0-9_])", script_text):
            errors.append(f"retired country tag remains live: {tag}")
    retained_sgo_flag = ROOT / "gfx/coat_of_arms/textured_emblems/te_sgo_united_flag.tga"
    if not retained_sgo_flag.is_file():
        errors.append("retained SGO united flag is missing")

    router = (ROOT / "common/on_actions/sb_on_actions.txt").read_text(encoding="utf-8-sig")
    handlers = (ROOT / "common/on_actions/sb_regional_on_action_handlers.txt").read_text(
        encoding="utf-8-sig"
    )
    if len(re.findall(r"^on_company_disbanded\s*=", router, re.MULTILINE)) != 1:
        errors.append("SB must register exactly one company-disband on-action")
    if len(re.findall(r"^sb_on_mozambique_company_disbanded\s*=", handlers, re.MULTILINE)) != 1:
        errors.append("SB must define exactly one Mozambique disband handler")
    if "on_treaty_ports_inherited" in script_text or "renege_treaty_ports_with" in script_text:
        errors.append("SB must not shadow or duplicate Vanilla treaty-port inheritance")

    journal = (ROOT / "common/journal_entries/1-11_sb_bechuanaland_corridor.txt").read_text(
        encoding="utf-8-sig"
    )
    for token in (
        "gui/com_journal_injects/situation_widgets.gui",
        "sb_bechuanaland_project_corridor_journal = yes",
    ):
        if token not in journal:
            errors.append(f"Bechuanaland JE is missing its CMF 1.68 journal projection: {token}")
    for token in (
        "com_set_situation_left_title =",
        "com_set_situation_right_title =",
    ):
        if token in journal:
            errors.append(f"Bechuanaland illustration still displays an actor title overlay: {token}")

    corridor_effects = (
        ROOT / "common/scripted_effects/sb_bechuanaland_corridor_effects.txt"
    ).read_text(encoding="utf-8-sig")
    for token in (
        "sb_bechuanaland_project_corridor_journal = {",
        "je:je_sb_bechuanaland_corridor ?= {",
    ):
        if token not in corridor_effects:
            errors.append(f"Bechuanaland singleton JE projection is missing: {token}")
    for token in (
        "com_remove_situation_left_title = yes",
        "com_remove_situation_right_title = yes",
        "com_situation_left_title_var",
        "com_situation_right_title_var",
    ):
        if token in corridor_effects:
            errors.append(f"Bechuanaland singleton JE projection retains obsolete title plumbing: {token}")
    progress_bars = (ROOT / "common/scripted_progress_bars/sb_progress_bars.txt").read_text(
        encoding="utf-8-sig"
    )
    bar = progress_bars.split("sb_bechuanaland_boer_swa_influence_bar = {", 1)[-1]
    bar = bar.split("########################## END ZULU", 1)[0]
    if "container:sb_bechuanaland_corridor_state = {" not in bar:
        errors.append("Bechuanaland influence bar does not read its named container")
    if len(re.findall(r"has_variable\s*=\s*sb_bechuanaland_influence_source_", bar)) != 14:
        errors.append(
            "Bechuanaland influence bar must read all 14 cached source variables"
        )
    if "c:GBR ?= {" not in bar:
        errors.append("Bechuanaland contextless influence bar lacks a stable country scope")
    container_guard = "container_exists = sb_bechuanaland_corridor_state"
    container_scope = "container:sb_bechuanaland_corridor_state = {"
    if container_guard not in bar or (
        container_scope in bar and bar.index(container_guard) > bar.index(container_scope)
    ):
        errors.append("Bechuanaland influence bar reads its container without an existence guard")
    if "owner = {" in bar or "scope:journal_entry = {" in bar:
        errors.append("Bechuanaland contextless influence bar enters an invalid trigger scope")
    for path in (ROOT / "gui").glob("journal*.gui") if (ROOT / "gui").exists() else ():
        errors.append(f"obsolete journal GUI override remains: {path.relative_to(ROOT)}")

    war_goal_count = 0
    for path in [
        path
        for base in ("common", "events")
        for path in (ROOT / base).rglob("*.txt")
    ]:
        source = path.read_text(encoding="utf-8-sig", errors="ignore")
        for match in re.finditer(r"\badd_war_goal\s*=\s*\{", source):
            war_goal_count += 1
            block = extract_braced(source, match.start())
            line = source.count("\n", 0, match.start()) + 1
            missing = [
                key for key in ("holder", "type") if not re.search(rf"\b{key}\s*=", block)
            ]
            if not re.search(r"\btarget_(?:country|state)\s*=", block):
                missing.append("target_country/state")
            if missing:
                errors.append(
                    f"{path.relative_to(ROOT)}:{line}: incomplete add_war_goal ({', '.join(missing)})"
                )

    detail = f"{war_goal_count} complete scripted war-goal blocks"
    return Check("1.15.3 release invariants", "FAIL" if errors else "PASS", "; ".join(errors or [detail]))


def check_local_override_inventory() -> Check:
    """Validate every locally checkable schema-3 inventory contract offline."""
    path = ROOT / "Docs/compatibility/override_inventory.json"
    inventory = json.loads(path.read_text(encoding="utf-8"))
    errors: list[str] = []
    if inventory.get("schema_version") != 3:
        errors.append("override inventory schema_version must be 3")

    def check_path_fields(value: object, label: str = "inventory") -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                child_label = f"{label}.{key}"
                if key in {"path", "mod_path", "mod_file", "upstream_file"} and child is not None:
                    if not is_safe_relative_path(child):
                        errors.append(f"unsafe inventory path: {child_label}={child!r}")
                check_path_fields(child, child_label)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                check_path_fields(child, f"{label}[{index}]")

    check_path_fields(inventory)
    if errors:
        return Check("local override inventory", "FAIL", "; ".join(errors))

    descriptor = (ROOT / "descriptor.mod").read_text(encoding="utf-8-sig")
    versions = re.findall(r'^\s*supported_version\s*=\s*"([^"]+)"', descriptor, re.MULTILINE)
    if versions != [inventory.get("target_game_version")]:
        errors.append("descriptor and override inventory target versions differ")

    for category, path_field, hash_field in (
        ("same_path_files", "path", "mod_sha256"),
        ("additive_overrides", "path", "mod_sha256"),
        ("localization_replace_files", "path", "mod_sha256"),
    ):
        for entry in inventory.get(category, []):
            relative = entry.get(path_field)
            if not is_safe_relative_path(relative):
                continue
            mod_path = ROOT / relative
            if not mod_path.is_file():
                errors.append(f"missing {category} file {relative}")
            elif entry.get(hash_field) != sha256(mod_path):
                errors.append(f"{category} hash drift: {relative}")

    keyed: dict[tuple[str, str, str], str] = {}
    for base in ("common", "events", "gui"):
        base_path = ROOT / base
        if not base_path.exists():
            continue
        for mod_path in base_path.rglob("*"):
            if not mod_path.is_file() or mod_path.suffix not in {".txt", ".gui"}:
                continue
            text = mod_path.read_text(encoding="utf-8-sig", errors="ignore")
            for match in top_level_matches(HARD_REPLACE_RE, text):
                identity = (mod_path.relative_to(ROOT).as_posix(), match.group(1), match.group(2))
                keyed[identity] = extract_braced(text, match.start())
    declared = {
        (entry.get("mod_path"), entry.get("directive"), entry.get("key")): entry
        for entry in inventory.get("keyed_overrides", [])
    }
    for identity in sorted(set(keyed) - set(declared)):
        errors.append(f"unmanifested keyed override: {identity}")
    for identity in sorted(set(declared) - set(keyed)):
        errors.append(f"stale keyed override: {identity}")
    for identity in sorted(set(keyed) & set(declared)):
        digest = hashlib.sha256(keyed[identity].encode("utf-8")).hexdigest()
        if declared[identity].get("mod_object_sha256") != digest:
            errors.append(f"keyed override hash drift: {identity}")

    registered_additive = {
        entry.get("path") for entry in inventory.get("additive_overrides", [])
    }
    keyed_paths = {identity[0] for identity in declared if identity[0]}
    zz_pattern = re.compile(r"^z{2,}_.+\.txt$")
    for base in ("common", "events"):
        base_path = ROOT / base
        if not base_path.is_dir():
            continue
        for mod_path in base_path.rglob("*.txt"):
            relative = mod_path.relative_to(ROOT).as_posix()
            if zz_pattern.match(mod_path.name) and relative not in registered_additive and relative not in keyed_paths:
                errors.append(f"unregistered zz_ override-style file: {relative}")

    registered_localization = {
        entry.get("path") for entry in inventory.get("localization_replace_files", [])
    }
    replace_root = ROOT / "localization/english/replace"
    if replace_root.is_dir():
        for mod_path in replace_root.rglob("*.yml"):
            relative = mod_path.relative_to(ROOT).as_posix()
            if relative not in registered_localization:
                errors.append(f"unregistered localization replace file: {relative}")

    return Check("local override inventory", "FAIL" if errors else "PASS", "; ".join(errors))


def run_command(name: str, command: list[str], cwd: Path = ROOT) -> Check:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, env=env)
    output = (result.stdout + result.stderr).strip()
    if result.returncode == 0:
        return Check(name, "PASS")
    tail = "\n".join(output.splitlines()[-12:])
    return Check(name, "FAIL", tail)


def run_advisory_command(name: str, command: list[str], cwd: Path = ROOT) -> Check:
    """Run a diagnostic as advisory while preserving true combined-stream order."""
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    result = subprocess.run(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env,
    )
    output = result.stdout.strip()
    if result.returncode != 0:
        detail = f"exit status {result.returncode}"
        if output:
            detail += "\n" + output
        return Check(name, "FAIL", detail)
    if name == "vic3-tiger":
        failures: list[str] = []
        try:
            config_arg = Path(command[command.index("--config") + 1]).resolve()
            mod_label = command[-1]
            config_text = config_arg.read_text(encoding="utf-8")
            match = re.search(r'load_mod\s*=\s*\{[^}]*label\s*=\s*"CMF"[^}]*mod\s*=\s*"((?:\\.|[^"\\])*)"', config_text)
            if match is None:
                raise ValueError("CMF load_mod entry is missing")
            cmf_text = match.group(1).replace('\\"', '"').replace('\\\\', '\\')
            expected_cmf = str(Path(cmf_text).resolve())
        except (ValueError, OSError, IndexError) as exc:
            failures.append(f"cannot derive exact Tiger invocation sentinels: {exc}")
        else:
            expected_lines = {
                f"Using conf file: {config_arg}",
                f"Using mod directory: {mod_label}",
                f"Loading secondary mod CMF from: {expected_cmf}",
            }
            actual_lines = {line.strip() for line in output.splitlines()}
            missing = sorted(expected_lines - actual_lines)
            if missing:
                failures.append("missing exact load sentinel(s): " + "; ".join(missing))
        lines = [line.strip() for line in output.splitlines() if line.strip()]
        summary_re = re.compile(
            r"fatal:\s*\d+,\s*error:\s*\d+,\s*warning:\s*\d+,\s*untidy:\s*\d+,\s*tips:\s*\d+"
        )
        if not lines or summary_re.fullmatch(lines[-1]) is None:
            failures.append("the final non-empty line is not Tiger's complete summary")
        if failures:
            return Check(name, "FAIL", "; ".join(failures) + "\n" + output)
    if output:
        # Tiger can exit 0 while still reporting unsupported-schema diagnostics.
        return Check(name, "WARN", output)
    return Check(name, "PASS")


def load_cmf_release_pin(
    inventory_path: Path = ROOT / "Docs/compatibility/override_inventory.json",
) -> tuple[str, str]:
    """Read the exact CMF release tag and asset digest from the override inventory."""
    try:
        inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read override inventory: {exc}") from exc
    dependencies = [
        dependency
        for dependency in inventory.get("dependencies", [])
        if dependency.get("name") == "Community Mod Framework"
    ]
    if len(dependencies) != 1:
        raise ValueError("override inventory must contain exactly one CMF dependency")
    dependency = dependencies[0]
    tag = dependency.get("release_tag")
    digest = dependency.get("asset_sha256")
    if not isinstance(tag, str) or not tag:
        raise ValueError("CMF dependency release_tag is missing")
    if dependency.get("version") != tag:
        raise ValueError("CMF dependency version and release_tag differ")
    if dependency.get("asset_name") != f"release-{tag}.zip":
        raise ValueError("CMF dependency asset_name does not match its exact release tag")
    if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
        raise ValueError("CMF dependency asset_sha256 must be 64 lowercase hexadecimal characters")
    return tag, digest


def cmf_sync_command(
    cmf_root: Path,
    inventory_path: Path = ROOT / "Docs/compatibility/override_inventory.json",
) -> list[str]:
    tag, digest = load_cmf_release_pin(inventory_path)
    return [
        sys.executable,
        "-B",
        "tools/sync_cmf.py",
        "--target",
        str(cmf_root),
        "--tag",
        tag,
        "--sha256",
        digest,
        "--check",
    ]


def check_cmf_install(
    cmf_root: Path, expected_version: str = CMF_PINNED_VERSION
) -> Check:
    metadata_path = cmf_root / ".metadata/metadata.json"
    errors: list[str] = []
    if not metadata_path.is_file():
        return Check("CMF compatibility", "FAIL", f"CMF is not installed at {cmf_root}")
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return Check("CMF compatibility", "FAIL", f"invalid CMF metadata: {exc}")
    if metadata.get("id") != CMF_ID:
        errors.append(f"unexpected metadata id {metadata.get('id')}")
    if metadata.get("version") != expected_version:
        errors.append(
            f"installed CMF is {metadata.get('version')}; SB is pinned to exact "
            f"{expected_version} and requires a rebase"
        )
    for relative in (
        "common/scripted_effects/com_general_effects.txt",
        "common/scripted_effects/com_international_situation_effects.txt",
        "common/console_command_macros/com_macros.txt",
        "gui/com_journal_injects/situation_widgets.gui",
    ):
        if not (cmf_root / relative).is_file():
            errors.append(f"missing CMF API file {relative}")
    try:
        from tools import cmf_patch
    except ImportError:
        import cmf_patch
    try:
        cmf_patch.verify_install(cmf_root)
    except (ValueError, OSError) as exc:
        errors.append(str(exc))
    return Check("CMF compatibility", "FAIL" if errors else "PASS", "; ".join(errors))


def find_game_root(explicit: str | None) -> Path | None:
    candidates = (
        [Path(explicit).expanduser()]
        if explicit is not None
        else [
            Path(os.environ["VIC3_GAME_ROOT"]).expanduser() if os.environ.get("VIC3_GAME_ROOT") else None,
            Path.home() / "Library/Application Support/Steam/steamapps/common/Victoria 3/game",
            Path.home() / ".local/share/Steam/steamapps/common/Victoria 3/game",
        ]
    )
    for path in candidates:
        try:
            if path and (path / "common").is_dir():
                return path.resolve()
        except OSError:
            continue
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-root", help="Optional Victoria 3 game directory for upstream comparison")
    parser.add_argument("--cmf-root", help="Optional Community Mod Framework directory")
    parser.add_argument(
        "--skip-cmf-sync",
        action="store_true",
        help="Use the installed CMF without querying or updating from GitHub",
    )
    parser.add_argument("--tiger", action="store_true", help="Run vic3-tiger when its binary and game root are available")
    args = parser.parse_args()

    game_root = find_game_root(args.game_root)
    if args.game_root and game_root is None:
        print(f"[FAIL] explicit Victoria 3 game root is invalid: {args.game_root}")
        return 1
    cmf_root = Path(args.cmf_root).expanduser().resolve() if args.cmf_root else DEFAULT_CMF_ROOT
    if args.cmf_root and not (cmf_root / "common").is_dir():
        print(f"[FAIL] explicit Community Mod Framework root is invalid: {args.cmf_root}")
        return 1
    checks = []
    try:
        cmf_tag, cmf_digest = load_cmf_release_pin()
    except ValueError as exc:
        cmf_tag = CMF_PINNED_VERSION
        checks.append(Check("CMF release pin", "FAIL", str(exc)))
        checks.append(Check("CMF release sync", "SKIP", "override inventory pin is invalid"))
    else:
        checks.append(
            Check(
                "CMF release pin",
                "PASS",
                f"exact tag {cmf_tag}, SHA-256 {cmf_digest}",
            )
        )
        if args.skip_cmf_sync:
            checks.append(Check("CMF release sync", "SKIP", "disabled by --skip-cmf-sync"))
        else:
            checks.append(run_command("CMF release sync", cmf_sync_command(cmf_root)))
    checks.extend([
        check_cmf_install(cmf_root, cmf_tag),
        run_command("unit tests", [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"]),
        check_local_override_inventory(),
        check_map_data(),
        check_localization(),
        check_on_action_router(),
        check_stale_symbols(),
        check_unused_symbols(),
        check_runtime_script_contracts(cmf_root=cmf_root, game_root=game_root),
        check_deferred_release_gates(),
        check_release_invariants(),
        check_delayed_lifecycle(),
    ])

    if game_root is None:
        checks.append(Check("naval network connectivity", "SKIP", "game root not available"))
        checks.append(Check("Vanilla/CMF override comparison", "SKIP", "game root not available"))
    else:
        checks.append(
            run_command(
                "naval network connectivity",
                [
                    sys.executable,
                    "-B",
                    "tools/check_naval_network.py",
                    "--game-root",
                    str(game_root),
                ],
            )
        )
        command = [sys.executable, "-B", "tools/check_override_inventory.py", "--game-root", str(game_root)]
        if cmf_root.is_dir():
            command.extend(("--cmf-root", str(cmf_root)))
        checks.append(run_command("Vanilla/CMF override comparison", command))

    if args.tiger:
        tiger = shutil.which("vic3-tiger")
        if tiger is None or game_root is None:
            checks.append(Check("vic3-tiger", "SKIP", "binary or game root not available"))
        elif subprocess.run([tiger, "--version"], capture_output=True, text=True).stdout.strip() == "vic3-tiger 1.19.0":
            checks.append(Check(
                "vic3-tiger", "WARN",
                "1.19.0 schema lacks 1.15 JE outcomes and once-only event fields; "
                "not run as a target validator. See evidence/1_15_0_implementation/tiger_schema.json."
            ))
        else:
            # Load CMF as a dependency through Tiger's config. A physical merge
            # would incorrectly audit CMF itself as part of the target mod.
            with tempfile.TemporaryDirectory(prefix="sb-tiger-") as temporary:
                config = Path(temporary) / "dependencies.conf"
                escaped_cmf = str(cmf_root).replace("\\", "\\\\").replace('"', '\\"')
                config.write_text(
                    'languages = { check = "english" }\n'
                    'filter = { show_vanilla = no show_loaded_mods = no }\n'
                    f'load_mod = {{ label = "CMF" mod = "{escaped_cmf}" }}\n',
                    encoding="utf-8",
                )
                command = [
                    tiger,
                    "-c",
                    "--no-color",
                    "--config",
                    str(config.resolve()),
                    "--game",
                    str(game_root.parent),
                    ROOT.name,
                ]
                checks.append(run_advisory_command("vic3-tiger", command, ROOT.parent))


    for check in checks:
        suffix = f": {check.detail}" if check.detail else ""
        print(f"[{check.status}] {check.name}{suffix}")
    failures = [check for check in checks if check.status == "FAIL"]
    print(f"\n{len(checks) - len(failures)}/{len(checks)} checks passed, warned, or skipped; {len(failures)} failed.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
