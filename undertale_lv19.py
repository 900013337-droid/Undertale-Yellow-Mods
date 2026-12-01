import os
import shutil
from pathlib import Path

# Original Undertale (Steam) save folder on Windows
SAVE_DIR = Path(os.environ.get("LOCALAPPDATA", "")) / "UNDERTALE"
SAVE_FILE = SAVE_DIR / "file0"

def main():
    if not SAVE_FILE.exists():
        print(f"Could not find Undertale's save file:\n{SAVE_FILE}")
        print("\nOpen Undertale once, save your game, and run this script again.")
        input("\nPress Enter to exit...")
        return

    print("Found Undertale save:", SAVE_FILE)
    print("Undertale's file0 is a structured save file; blindly changing bytes")
    print("can corrupt progress. This script does not guess offsets or overwrite it.")
    print("\nMake a backup before using a save editor that supports your game version:")
    backup = SAVE_FILE.with_name("file0.backup")
    if not backup.exists():
        shutil.copy2(SAVE_FILE, backup)
        print("Backup created:", backup)
    else:
        print("Backup already exists:", backup)

    print("\nTo set LV 19 safely, use a save editor that explicitly supports")
    print("original Undertale and edit the EXP/LOVE fields together.")
    input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()
