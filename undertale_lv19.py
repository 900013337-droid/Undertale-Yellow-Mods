from pathlib import Path
import os
import shutil

# Original UNDERTALE (Steam/PC) save editor: sets LOVE/LV to 19.
SAVE_PATH = Path(os.environ["LOCALAPPDATA"]) / "UNDERTALE" / "file0"
LV_LINE = 1       # Line 2: LOVE (LV)
EXP_LINE = 9      # Line 10: EXP
TARGET_LV = "19"
TARGET_EXP = "40000"  # EXP threshold for LV 19

def main():
    if not SAVE_PATH.is_file():
        print(f"Save file not found:\n{SAVE_PATH}")
        print("Open Undertale, make a save at a SAVE point, then try again.")
        input("\nPress Enter to close...")
        return

    print("Close Undertale completely before continuing.")
    input("Press Enter when the game is closed...")

    raw = SAVE_PATH.read_bytes()
    lines = raw.splitlines(keepends=True)

    if len(lines) <= EXP_LINE:
        print("This does not look like a standard PC Undertale file0.")
        print("Nothing was changed.")
        input("\nPress Enter to close...")
        return

    def replace_value(line, value):
        if line.endswith(b"\r\n"):
            ending = b"\r\n"
        elif line.endswith(b"\n") or line.endswith(b"\r"):
            ending = line[-1:]
        else:
            ending = b""
        return value.encode("ascii") + ending

    for index, label in ((LV_LINE, "LV"), (EXP_LINE, "EXP")):
        if not lines[index].strip().isdigit():
            print(f"Expected a number on the {label} line. Nothing changed.")
            input("\nPress Enter to close...")
            return

    backup = SAVE_PATH.with_name("file0.backup-before-LV19")
    if not backup.exists():
        shutil.copy2(SAVE_PATH, backup)

    lines[LV_LINE] = replace_value(lines[LV_LINE], TARGET_LV)
    lines[EXP_LINE] = replace_value(lines[EXP_LINE], TARGET_EXP)

    temp = SAVE_PATH.with_name("file0.tmp")
    temp.write_bytes(b"".join(lines))
    temp.replace(SAVE_PATH)

    print("\nUpdated Undertale save: LV 19, EXP 40000.")
    print(f"Original backup: {backup}")
    print("If Steam Cloud restores the old save, it may overwrite this edit.")
    input("\nPress Enter to close...")

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nError: {error}")
        input("Press Enter to close...")
