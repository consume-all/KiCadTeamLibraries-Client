from pathlib import Path

from ...domain.kicad_ids import KiCadLibAndPartId

def get_symbol_lib_path(repo_root: Path, lib_name: str) -> Path | None:
    if not repo_root.is_dir():
        raise ValueError("Invalid repo_root: {0}".format(repo_root))
    clean_lib_name = lib_name.strip()
    if not clean_lib_name:
        raise ValueError("'lib_name' must not be empty.")
    symbol_lib_path = repo_root / "Symbols" / (clean_lib_name + ".kicad_sym")
    if symbol_lib_path.exists():
        return symbol_lib_path
    else:
        return None

def get_footprint_file_path(repo_root: Path, part_lib_and_id: KiCadLibAndPartId) -> Path | None:
    if not repo_root.is_dir():
        raise ValueError("Invalid repo_root: {0}".format(repo_root))

    part_lib = part_lib_and_id.library
    part_id = part_lib_and_id.part

    part_path = repo_root / "Footprints" / (part_lib + ".pretty") / (part_id + ".kicad_mod")

    if part_path.exists():
        return part_path

    return None
