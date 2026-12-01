from __future__ import annotations

import csv
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

# UNDERTALE (Windows PC / Steam)
# LV 19 requires 50,000 EXP. 40,000 EXP is not enough.
TARGET_LV = 19
TARGET_EXP = 50000
TARGET_MAX_HP = 92
TARGET_ATK = 36
TARGET_DEF = 4

# 1-based positions from the commonly documented Undertale file0 layout.
# Python uses zero-based indexes below.
LINE_LV = 1       # Line 2
LINE_HP = 2       # Line 3: current HP
LINE_MAX_HP = 3   # Line 4: maximum HP
LINE_ATK = 4      # Line 5: base ATK
LINE_DEF = 6      # Line 7: base DEF
LINE_EXP = 9      # Line 10

SAVE_DIR = Path(os.environ.get("LOCALAPPDATA", "")) / "UNDERTALE"
MAIN_SAVE = SAVE_DIR / "file0"
RECOVERY_SAVE = SAVE_DIR / "file9"


def pause() -> None:
    try:
        input("\nPress Enter to close...")
    except EOFError:
        pass


def windows_processes() -> set[str]:
    """Return running Windows process image names using built-in tasklist."""
    if os.name != "nt":
        raise RuntimeError("This tool is intended for Windows PC Undertale saves.")

    result = subprocess.run(
        ["tasklist", "/FO", "CSV", "/NH"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    names: set[str] = set()
    for row in csv.reader(result.stdout.splitlines()):
        if row:
            names.add(row[0].strip().lower())
    return names


def check_game_and_steam_closed() -> None:
    names = windows_processes()
    game_names = {"undertale.exe", "undertale"}
    if names.intersection(game_names):
        raise RuntimeError(
            "UNDERTALE is still running. Close the game completely, then run this tool again."
        )
    if "steam.exe" in names:
        raise RuntimeError(
            "Steam is still running. Exit Steam completely (Steam menu > Exit), "
            "then run this tool again. The script will not edit while Steam is open."
        )


def split_and_validate(path: Path) -> list[bytes]:
    raw = path.read_bytes()
    lines = raw.splitlines(keepends=True)
    required = max(LINE_LV, LINE_HP, LINE_MAX_HP, LINE_ATK, LINE_DEF, LINE_EXP)
    if len(lines) <= required:
        raise ValueError(
            f"{path.name} has only {len(lines)} lines; it does not look like a standard Undertale save."
        )

    for index, label in (
        (LINE_LV, "LV"),
        (LINE_HP, "current HP"),
        (LINE_MAX_HP, "maximum HP"),
        (LINE_ATK, "ATK"),
        (LINE_DEF, "DEF"),
        (LINE_EXP, "EXP"),
    ):
        if not lines[index].strip().isdigit():
            raise ValueError(
                f"{path.name}: line {index + 1} ({label}) is not a plain number. "
                "Nothing has been changed."
            )
    return lines


def with_line_value(original: bytes, value: int) -> bytes:
    if original.endswith(b"\r\n"):
        ending = b"\r\n"
    elif original.endswith(b"\n") or original.endswith(b"\r"):
        ending = original[-1:]
    else:
        ending = b""
    return str(value).encode("ascii") + ending


def build_updated_save(path: Path) -> tuple[bytes, dict[str, tuple[str, str]]]:
    lines = split_and_validate(path)
    old_values = {
        "LV": lines[LINE_LV].strip().decode("ascii"),
        "HP": lines[LINE_HP].strip().decode("ascii"),
        "Max HP": lines[LINE_MAX_HP].strip().decode("ascii"),
        "ATK": lines[LINE_ATK].strip().decode("ascii"),
        "DEF": lines[LINE_DEF].strip().decode("ascii"),
        "EXP": lines[LINE_EXP].strip().decode("ascii"),
    }

    # Set matching level/experience and the LV 19 base stats.
    # Keep the player's current HP at or below the new 92 HP maximum.
    current_hp = int(old_values["HP"])
    safe_current_hp = min(max(current_hp, 1), TARGET_MAX_HP)
    replacements = {
        LINE_LV: TARGET_LV,
        LINE_HP: safe_current_hp,
        LINE_MAX_HP: TARGET_MAX_HP,
        LINE_ATK: TARGET_ATK,
        LINE_DEF: TARGET_DEF,
        LINE_EXP: TARGET_EXP,
    }

    for index, value in replacements.items():
        lines[index] = with_line_value(lines[index], value)

    new_values = {
        "LV": str(TARGET_LV),
        "HP": str(safe_current_hp),
        "Max HP": str(TARGET_MAX_HP),
        "ATK": str(TARGET_ATK),
        "DEF": str(TARGET_DEF),
        "EXP": str(TARGET_EXP),
    }
    changes = {key: (old_values[key], new_values[key]) for key in old_values}
    return b"".join(lines), changes


def atomic_write(path: Path, data: bytes) -> None:
    """Write to a temp file in the same folder, then atomically replace."""
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=path.parent, prefix=path.name + ".", suffix=".tmp", delete=False
        ) as temp:
            temp.write(data)
            temp.flush()
            os.fsync(temp.fileno())
            temp_path = Path(temp.name)

        # Preserve the original file's basic metadata where possible.
        try:
            shutil.copystat(path, temp_path)
        except OSError:
            pass

        temp_path.replace(path)
        temp_path = None

        # Read the file back and verify the bytes exactly match what we wrote.
        if path.read_bytes() != data:
            raise OSError(f"Verification failed after writing {path.name}.")
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass


def main() -> int:
    print("UNDERTALE — LV 19 SAVE FIX")
    print("=" * 34)
    print(f"Save folder: {SAVE_DIR}")
    print(f"Main save:   {MAIN_SAVE}")
    print()

    if os.name != "nt":
        print("This script must be run on Windows.")
        return 1
    if not os.environ.get("LOCALAPPDATA"):
        print("Windows LOCALAPPDATA was not found.")
        return 1
    if not MAIN_SAVE.is_file():
        print("Could not find file0.")
        print("Open UNDERTALE, save at a SAVE point, close the game, and try again.")
        return 1

    print("BEFORE CONTINUING:")
    print("1. In Steam Library, right-click UNDERTALE > Properties > General.")
    print("2. Turn OFF the game's Steam Cloud / Cloud Synchronization toggle.")
    print("3. Exit UNDERTALE and then exit Steam completely (Steam menu > Exit).")
    print("4. Do not reopen Steam until this script finishes.")
    print()
    confirmation = input(
        "Type CLOUD-OFF only after you have disabled Cloud and exited Steam: "
    ).strip()
    if confirmation != "CLOUD-OFF":
        print("Cancelled. No save files were changed.")
        return 1

    try:
        check_game_and_steam_closed()
    except (RuntimeError, subprocess.SubprocessError) as error:
        print(f"\nPre-check failed: {error}")
        return 1

    # Prepare all target files first, so validation errors cause no partial edit.
    targets = [MAIN_SAVE]
    if RECOVERY_SAVE.is_file():
        targets.append(RECOVERY_SAVE)

    prepared: dict[Path, bytes] = {}
    change_reports: dict[Path, dict[str, tuple[str, str]]] = {}
    try:
        for path in targets:
            updated, changes = build_updated_save(path)
            prepared[path] = updated
            change_reports[path] = changes
    except (OSError, ValueError, UnicodeError) as error:
        print(f"\nSave validation failed: {error}")
        print("Nothing has been changed.")
        return 1

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = SAVE_DIR.parent / f"UNDERTALE_LV19_BACKUP_{stamp}"
    try:
        backup_dir.mkdir(parents=True, exist_ok=False)
        for path in targets:
            shutil.copy2(path, backup_dir / path.name)
    except OSError as error:
        print(f"\nCould not create complete backups: {error}")
        print("Nothing has been changed.")
        return 1

    try:
        # Write file0 first, then file9 if it exists, so the hidden recovery copy
        # does not restore the old level after a Game Over.
        for path in targets:
            atomic_write(path, prepared[path])
    except OSError as error:
        print(f"\nA write failed: {error}")
        print(f"Original copies are in: {backup_dir}")
        print("Restore those copies if one file was updated and the other was not.")
        return 1

    print("\nSUCCESS — saved values were written and read back successfully.")
    for path in targets:
        print(f"\n{path.name}:")
        for label, (before, after) in change_reports[path].items():
            print(f"  {label:7} {before} -> {after}")
    print(f"\nBackup folder: {backup_dir}")
    print("Steam Cloud should remain OFF for UNDERTALE, or an older cloud copy may return.")
    print("Now open the game and load your save. LV 19 requires 50,000 EXP.")
    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
    except Exception as error:
        print(f"\nUnexpected error: {type(error).__name__}: {error}")
        exit_code = 1
    finally:
        pause()
    sys.exit(exit_code)
