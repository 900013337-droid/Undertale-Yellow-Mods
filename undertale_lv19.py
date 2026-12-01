from pathlib import Path
import os
import shutil
import tempfile

# Original UNDERTALE (Steam/PC) save editor: sets LOVE/LV to 19.
# The game must be completely closed before you run this script.

def get_save_path():
    local_app_data = os.environ.get("LOCALAPPDATA")

    if local_app_data:
        base = Path(local_app_data)
    elif os.name == "nt":
        base = Path.home() / "AppData" / "Local"
    else:
        raise RuntimeError(
            "This script is for the Windows PC version of Undertale. "
            "LOCALAPPDATA was not found."
        )

    return base / "UNDERTALE" / "file0"


SAVE_PATH = get_save_path()
LV_LINE = 1       # Line 2: LOVE (LV), using zero-based indexing
EXP_LINE = 9      # Line 10: EXP, using zero-based indexing
TARGET_LV = b"19"
TARGET_EXP = b"40000"


def replace_line_value(line, value):
    """Replace a line's contents while preserving its original line ending."""
    if line.endswith(b"\r\n"):
        ending = b"\r\n"
    elif line.endswith(b"\n") or line.endswith(b"\r"):
        ending = line[-1:]
    else:
        ending = b""

    return value + ending


def pause():
    try:
        input("\nPress Enter to close...")
    except EOFError:
        pass


def main():
    print("UNDERTALE LV 19 SAVE EDITOR")
    print("---------------------------")
    print(f"Save file:\n{SAVE_PATH}\n")

    if not SAVE_PATH.is_file():
        print("Save file not found.")
        print("Open Undertale, create a save at a SAVE point, and close the game.")
        print("Then run this script again.")
        return

    input("Make sure Undertale is completely closed, then press Enter...")

    try:
        raw = SAVE_PATH.read_bytes()
    except OSError as error:
        print(f"Could not read the save file: {error}")
        return

    lines = raw.splitlines(keepends=True)

    if len(lines) <= EXP_LINE:
        print("This does not look like a standard PC Undertale file0.")
        print("The save has not been changed.")
        return

    # Check both fields before making any changes.
    for index, label in ((LV_LINE, "LV"), (EXP_LINE, "EXP")):
        if not lines[index].strip().isdigit():
            print(f"The {label} line does not contain a valid number.")
            print("The save has not been changed.")
            return

    # Keep the first untouched copy of the original save.
    backup = SAVE_PATH.with_name("file0.backup-before-LV19")
    try:
        if not backup.exists():
            shutil.copy2(SAVE_PATH, backup)
    except OSError as error:
        print(f"Could not create the backup: {error}")
        print("The save has not been changed.")
        return

    lines[LV_LINE] = replace_line_value(lines[LV_LINE], TARGET_LV)
    lines[EXP_LINE] = replace_line_value(lines[EXP_LINE], TARGET_EXP)
    updated_data = b"".join(lines)

    # Write to a temporary file in the same folder, then replace file0.
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=SAVE_PATH.parent,
            prefix="file0_",
            suffix=".tmp",
            delete=False
        ) as temp_file:
            temp_file.write(updated_data)
            temp_path = Path(temp_file.name)

        temp_path.replace(SAVE_PATH)
        temp_path = None
    except OSError as error:
        print(f"Could not update the save file: {error}")
        print("Your original save should still be intact.")
        return
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass

    print("\nSuccess! The save was updated to LV 19 with 40000 EXP.")
    print(f"Backup of the original save:\n{backup}")
    print("\nIf Steam Cloud restores an older save, it may undo this change.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nUnexpected error: {error}")
    finally:
        pause()
