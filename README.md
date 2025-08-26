# prepend_text.py

A professional Python utility to **prepend the contents of a text file** to all files with given extensions inside a directory tree.

---

## Table of Contents

- [Features](#features)
- [Requirements](#requirements)
- [Usage](#usage)
  - [Positional arguments](#positional-arguments)
  - [Options](#options)
- [Examples](#examples)
- [Typical Use-Cases](#typical-use-cases)
- [Tips & Best Practices](#tips--best-practices)
- [Output Example](#output-example)
- [License](#license)

---

## Features

- 🔍 Recursive search in subdirectories
- 🎯 Support for multiple file extensions
- 🚫 Exclude directories or filename patterns (e.g., `.git`, `venv`, `*.min.js`)
- 📝 Dry-run mode (preview without changing files)
- 💾 Optional backup of modified files (`.bak`)
- ⚡ Parallel execution with configurable workers
- 📊 Progress bar with [`tqdm`](https://pypi.org/project/tqdm/)
- 🗂️ Optional logging into a file

---

## Requirements

- Python **3.8+**
- Install dependencies (only `tqdm` is required):

```bash
pip install tqdm
```

---

## Usage

```bash
python prepend_text.py DIRECTORY HEADER_FILE --ext EXTENSIONS [options]
```

### Positional arguments

- `DIRECTORY` — root directory where files will be searched.
- `HEADER_FILE` — text file whose content will be prepended.

### Options

- `-e, --ext EXT [EXT ...]` — list of file extensions (e.g. `.py .js .html`) **[required]**
- `--dry-run` — show which files would be modified, but do not modify them.
- `--backup` — create a backup copy before modification (`file.ext.bak`).
- `-x, --exclude PATTERN [...]` — exclude directories or filename patterns (e.g. `venv .git *.min.js`).
- `-w, --workers N` — number of worker threads (default = number of CPU cores).
- `-l, --logfile FILE` — optional logfile to save all actions.

---

## Examples

### Basic usage

Prepend the contents of `header.txt` to all Python files in `./src`:

```bash
python prepend_text.py ./src header.txt --ext .py
```

### Multiple extensions

```bash
python prepend_text.py ./project header.txt --ext .py .js .html
```

### Excluding directories and minified files

```bash
python prepend_text.py ./project header.txt --ext .js -x node_modules .git *.min.js
```

### Dry-run mode

Preview which files would be modified:

```bash
python prepend_text.py ./src header.txt --ext .py --dry-run
```

### Backup mode

Make a `.bak` copy before changes:

```bash
python prepend_text.py ./src header.txt --ext .py --backup
```

### Logging to a file

```bash
python prepend_text.py ./src header.txt --ext .py -l prepend.log
```

---

## Typical Use-Cases

1. **Add License Header**

   ```bash
   python prepend_text.py ./src LICENSE.txt --ext .py .js --backup
   ```

   Automatically prepends license text to all source files.

2. **Add Documentation Header**

   ```bash
   python prepend_text.py ./docs header.md --ext .md --dry-run
   ```

   Preview adding a standard documentation header to markdown files.

3. **Auto-Insert Config Template**

   ```bash
   python prepend_text.py ./config template.cfg --ext .cfg --exclude old_configs
   ```

   Insert a template header into configuration files, skipping old directories.

4. **Bulk Update Source Files**
   ```bash
   python prepend_text.py ./project update.txt --ext .py .js .html --workers 8 --logfile update.log
   ```
   Use multi-threading and logging to efficiently update large projects.

---

## Tips & Best Practices

- **Always start with `--dry-run`** to preview changes without modifying files.
- **Use backups (`--backup`)** for critical files, especially in large projects.
- **Careful with exclude patterns**: use `*.min.js` to skip minified files, or `.git`/`venv` for directories.
- **Limit workers** if running on machines with low resources; too many threads may slow down the system.
- **Log important runs** with `--logfile` for auditing or rollback purposes.
- **Combine with version control** (Git, SVN) to revert changes if something goes wrong.
- **UTF-8 encoding assumption**: ensure all target files are UTF-8 encoded to prevent errors.

---

## Output Example

```
[INFO] Found 350 files. Using 8 workers...

Processing: 100%|██████████████████████| 350/350 [00:01<00:00, 192.54file/s]
[OK] Text prepended: ./src/app.py
[SKIP] Already contains header: ./src/utils.js
[DRY-RUN] Would modify: ./src/test.min.js

===== Summary =====
Total files found : 350
Modified          : 280
Skipped (duplicate): 65
Failed            : 5
Dry-run (no changes): 0
```

---

## License

MIT License © 2025
