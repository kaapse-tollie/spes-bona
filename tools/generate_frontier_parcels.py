"""Rebuild the literal worldwide BSA handover table with python3 -m tools.generate_frontier_parcels."""
from collections import Counter
from pathlib import Path
import re

from tools.check_override_inventory import extract_top_level_blocks
from tools.validate import ROOT, find_game_root

EFFECT_DIRECTORY = ROOT / "common/scripted_effects"
REGIONAL = EFFECT_DIRECTORY / "sb_frontier_republics_parcels.txt"
WORLD = EFFECT_DIRECTORY / "sb_frontier_republics_world_parcels.txt"


def effective_land_map(game):
    """Read Vanilla's land and strategic regions with SB's map and keyed overrides."""
    relative = Path("map_data/state_regions")
    files = {f.name: f for base in (game, ROOT) for f in (base / relative).glob("*.txt")}
    provinces = {}
    for filename, path in sorted(files.items()):
        if filename == "99_seas.txt":
            continue
        source = re.sub(r"#.*", "", path.read_text(encoding="utf-8-sig"))
        for state, body in extract_top_level_blocks(source).items():
            field = re.search(r"\bprovinces\s*=\s*\{([^}]+)", body)
            provinces[state] = re.findall(r"\bx[0-9A-Fa-f]{6}\b", field[1])

    regions = {}
    for base in (game, ROOT):
        for path in sorted((base / "common/strategic_regions").glob("*.txt")):
            source = re.sub(r"#.*", "", path.read_text(encoding="utf-8-sig")).replace("REPLACE:", "")
            for region, body in extract_top_level_blocks(source).items():
                field = re.search(r"\bstates\s*=\s*\{([^}]+)", body)
                states = re.findall(r"\bSTATE_[A-Z0-9_]+", field[1])
                regions[region] = [state for state in states if state in provinces]
    regions = {r: states for r, states in regions.items() if states}
    if Counter(state for states in regions.values() for state in states) != Counter(provinces.keys()):
        raise ValueError("The effective strategic regions must contain every land state exactly once")
    return provinces, regions


def world_parcel_script(provinces, regions):
    nearby = set(re.findall(r"\bthis = s:(STATE_[A-Z0-9_]+)", REGIONAL.read_text(encoding="utf-8-sig")))
    routes = {
        region: [state for state in sorted(states) if state not in nearby]
        for region, states in sorted(regions.items())
    }
    routes = {region: states for region, states in routes.items() if states}
    out = [
        "# Generated from the effective map by tools/generate_frontier_parcels.py.",
        "# Only entered for a mixed BSA partition outside its usual colonial frontier.",
        "# Route to the one strategic region and one state before checking literal map colours.",
        "sb_frontier_deliver_remote_bsa_partition = {",
    ]
    for i, region in enumerate(routes):
        out.append(f"\t{'if' if i == 0 else 'else_if'} = {{")
        out.append(f"\t\tlimit = {{ region = sr:{region} }}")
        out.append(f"\t\tsb_frontier_bsa_{region}_parcels = yes")
        out.append("\t}")
    out.append("}")
    for region, states in routes.items():
        out.extend(["", f"sb_frontier_bsa_{region}_parcels = {{"])
        for i, state in enumerate(states):
            out.append(f"\t{'if' if i == 0 else 'else_if'} = {{")
            out.append(f"\t\tlimit = {{ this = s:{state} }}")
            colours = provinces[state]
            for start in range(0, len(colours), 8):
                group = colours[start:start + 8]
                if len(group) == 8:
                    arguments = " ".join(f"{k} = {v}" for k, v in zip("ABCDEFGH", group))
                    out.append(f"\t\tsb_frontier_bsa_eight_parcels = {{ {arguments} }}")
                else:
                    out.extend(f"\t\tsb_frontier_bsa_parcel = {{ PROVINCE = {p} }}" for p in group)
            out.append("\t}")
        out.append("}")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    game_root = find_game_root(None)
    if game_root is None:
        raise SystemExit("The installed Victoria 3 game directory is required")
    WORLD.write_text(world_parcel_script(*effective_land_map(game_root)), encoding="utf-8-sig")
