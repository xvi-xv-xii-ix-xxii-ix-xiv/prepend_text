#!/usr/bin/env python3
"""
prepend_text.py — a utility for prepending the contents of a text file
to the beginning of all files with given extensions inside a directory tree.

Key features:
- Recursive search in subdirectories
- Supports multiple extensions
- Exclusion rules for directories and filename patterns
- Dry-run mode (preview without modifying)
- Optional backup of modified files
- Parallel execution using threads
- Progress bar with `tqdm`
- Optional logging into a file

Example usage:
    python prepend_text.py /path/to/dir header.txt \
        --ext .py .js \
        --backup \
        --exclude venv .git *.min.js \
        --workers 8 \
        --logfile prepend.log
"""

import argparse
from pathlib import Path
import sys
import shutil
import fnmatch
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
from tqdm import tqdm


def parse_args() -> argparse.Namespace:
    """
    Parse command-line arguments.
    Returns:
        argparse.Namespace: Parsed arguments object.
    """
    parser = argparse.ArgumentParser(
        description="Prepend the contents of a text file to files with specified extensions."
    )
    parser.add_argument(
        "directory", type=Path, help="Root directory to start recursive search."
    )
    parser.add_argument(
        "textfile", type=Path, help="Text file whose contents will be prepended."
    )
    parser.add_argument(
        "--ext",
        "-e",
        nargs="+",
        required=True,
        help="List of file extensions to target (e.g., .py .js .html).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would be changed without modifying any files.",
    )
    parser.add_argument(
        "--backup",
        action="store_true",
        help="Create a backup copy (*.bak) before modifying each file.",
    )
    parser.add_argument(
        "--exclude",
        "-x",
        nargs="*",
        default=[],
        help="Exclude directories or filename patterns (e.g., venv .git *.min.js).",
    )
    parser.add_argument(
        "--workers",
        "-w",
        type=int,
        default=os.cpu_count(),
        help="Number of worker threads (default = number of CPU cores).",
    )
    parser.add_argument(
        "--logfile",
        "-l",
        type=Path,
        help="Optional path to a logfile to record actions.",
    )
    return parser.parse_args()


def log_message(msg: str, logfile: Path | None = None, err: bool = False):
    """
    Print a message to stdout/stderr and optionally append it to a logfile.

    Args:
        msg (str): The message to print.
        logfile (Path | None): Path to a logfile or None (disabled).
        err (bool): If True, print to stderr instead of stdout.
    """
    stream = sys.stderr if err else sys.stdout
    print(msg, file=stream)
    if logfile:
        try:
            with logfile.open("a", encoding="utf-8") as lf:
                lf.write(msg + "\n")
        except Exception:
            # Logging failure should not interrupt main process
            pass


def should_exclude(path: Path, excludes: list[str]) -> bool:
    """
    Determine if a file should be excluded based on exclusion rules.

    Args:
        path (Path): Path to a file or directory.
        excludes (list[str]): List of exclusion patterns.

    Returns:
        bool: True if path should be excluded, False otherwise.
    """
    for ex in excludes:
        # Exclude by directory name
        if ex in path.parts:
            return True
        # Exclude by filename pattern (e.g., *.min.js)
        if fnmatch.fnmatch(path.name, ex):
            return True
    return False


def prepend_text_to_file(
    file_path: Path, text: str, backup: bool, dry_run: bool
) -> str:
    """
    Prepend given text to a file, with backup and dry-run options.

    Args:
        file_path (Path): Path to the target file.
        text (str): Text to prepend.
        backup (bool): Whether to create a backup before modification.
        dry_run (bool): If True, no actual modification occurs.

    Returns:
        str: Status code: 'changed', 'skipped', 'failed', 'dry-run'.
    """
    if dry_run:
        return "dry-run"

    try:
        original = file_path.read_text(encoding="utf-8")
    except Exception:
        return "failed"

    # Avoid duplication if header already present
    if original.startswith(text):
        return "skipped"

    # Create backup if requested
    if backup:
        try:
            backup_path = file_path.with_suffix(file_path.suffix + ".bak")
            shutil.copy2(file_path, backup_path)
        except Exception:
            return "failed"

    # Write new content
    try:
        file_path.write_text(text + original, encoding="utf-8")
    except Exception:
        return "failed"

    return "changed"


def main() -> None:
    """
    Main function:
    - Parse arguments
    - Collect target files
    - Prepend text with optional backup and dry-run
    - Display progress and statistics
    """
    args = parse_args()
    logfile = args.logfile

    # Validate input paths
    if not args.directory.is_dir():
        log_message(f"[ERROR] {args.directory} is not a directory", logfile, err=True)
        sys.exit(1)

    if not args.textfile.is_file():
        log_message(f"[ERROR] {args.textfile} is not a file", logfile, err=True)
        sys.exit(1)

    # Load header text
    try:
        header_text = args.textfile.read_text(encoding="utf-8")
    except Exception as e:
        log_message(f"[ERROR] Failed to read {args.textfile}: {e}", logfile, err=True)
        sys.exit(1)

    # Normalize extensions (ensure leading dot and lowercase)
    exts = {
        ext.lower() if ext.startswith(".") else f".{ext.lower()}" for ext in args.ext
    }
    excludes = list(args.exclude)

    # Collect files to process
    files_to_process = [
        f
        for f in args.directory.rglob("*")
        if f.is_file() and f.suffix.lower() in exts and not should_exclude(f, excludes)
    ]

    if not files_to_process:
        log_message("[INFO] No matching files found.", logfile)
        return

    total = len(files_to_process)
    changed = skipped = failed = dry_run_count = 0

    log_message(
        f"[INFO] Found {total} files. Using {args.workers} workers...\n", logfile
    )

    # Parallel execution with progress bar
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        future_to_file = {
            executor.submit(
                prepend_text_to_file, f, header_text, args.backup, args.dry_run
            ): f
            for f in files_to_process
        }

        for future in tqdm(
            as_completed(future_to_file), total=total, desc="Processing", unit="file"
        ):
            f = future_to_file[future]
            try:
                status = future.result()
            except Exception as e:
                log_message(f"[ERROR] Unexpected error in {f}: {e}", logfile, err=True)
                failed += 1
                continue

            if status == "changed":
                changed += 1
                log_message(f"[OK] Text prepended: {f}", logfile)
            elif status == "skipped":
                skipped += 1
                log_message(f"[SKIP] Already contains header: {f}", logfile)
            elif status == "failed":
                failed += 1
                log_message(f"[ERROR] Failed to process {f}", logfile, err=True)
            elif status == "dry-run":
                dry_run_count += 1
                log_message(f"[DRY-RUN] Would modify: {f}", logfile)

    # Summary report
    log_message("\n===== Summary =====", logfile)
    log_message(f"Total files found : {total}", logfile)
    log_message(f"Modified          : {changed}", logfile)
    log_message(f"Skipped (duplicate): {skipped}", logfile)
    log_message(f"Failed            : {failed}", logfile)
    if args.dry_run:
        log_message(f"Dry-run (no changes): {dry_run_count}", logfile)


if __name__ == "__main__":
    main()
