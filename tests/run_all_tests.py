"""Master test runner for Neon Eternal.

Executes all verification suites (test_step1 through test_step7) in order,
reports structured status, and verifies that the Windows environment is
clean and taskbar is restored.
"""

from __future__ import annotations
import subprocess
import sys
import time
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TESTS_DIR.parent
SRC_DIR = PROJECT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

TEST_SUITES = [
    ("Step 1: Foundation, Logging, Config & Mutex", "test_step1.py"),
    ("Step 2: Dynamic Island & Win32 Acrylic Blur", "test_step2.py"),
    ("Step 3: Taskbar Hider & Watchdog Subprocess", "test_step3.py"),
    ("Step 4: Static & Live VLC Wallpaper Engine", "test_step4.py"),
    ("Step 5: Expanded Island & System Controls", "test_step5.py"),
    ("Step 6: Settings Window & Preferences GUI", "test_step6.py"),
    ("Step 7: Standalone Binaries & Installer Exe", "test_step7.py"),
]


def run_suite(name: str, filename: str) -> tuple[bool, float, str]:
    script_path = TESTS_DIR / filename
    if not script_path.exists():
        return False, 0.0, f"File {filename} not found."

    start_time = time.time()
    res = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(PROJECT_DIR),
        capture_output=True,
        text=True,
    )
    duration = time.time() - start_time
    output = res.stdout + ("\n" + res.stderr if res.stderr else "")
    return res.returncode == 0, duration, output


def main() -> int:
    print("=================================================================")
    print("       NEON ETERNAL — MASTER VERIFICATION TEST RUNNER            ")
    print("=================================================================\n")

    all_passed = True
    results = []

    for name, script in TEST_SUITES:
        print(f"[*] Running {name} ({script})...", end=" ", flush=True)
        passed, duration, output = run_suite(name, script)
        status_str = "PASS" if passed else "FAIL"
        print(f"[{status_str}] ({duration:.2f}s)")
        results.append((name, status_str, duration))
        if not passed:
            all_passed = False
            print("\n--- FAILURE LOG ---")
            print(output)
            print("-------------------\n")

    print("\n=================================================================")
    print("                    TEST SUMMARY REPORT                          ")
    print("=================================================================")
    for name, status, duration in results:
        print(f"  {status:4s} | {duration:5.2f}s | {name}")
    print("-----------------------------------------------------------------")

    # Safety check: ensure taskbar is visible
    try:
        from neon_eternal.win32.taskbar import is_taskbar_visible, show_taskbar
        if not is_taskbar_visible():
            show_taskbar()
            print("[SAFEGUARD] Taskbar was verified and restored to visible.")
        else:
            print("[SAFEGUARD] Taskbar verified visible.")
    except Exception as e:
        print(f"[SAFEGUARD] Note on taskbar check: {e}")

    if all_passed:
        print("\nALL VERIFICATION SUITES PASSED CLEANLY (100% SUCCESS)!")
        return 0
    else:
        print("\nONE OR MORE VERIFICATION SUITES FAILED.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
