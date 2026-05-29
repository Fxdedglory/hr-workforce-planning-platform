# Python Environment Diagnostics

Diagnostic date: 2026-05-29

## Result

Python is usable locally through an explicit Python 3.13.7 executable and through the Python launcher executable, but `python`, `python3`, and `py` are not currently usable from `PATH`.

Usable interpreter selected for verification:

```text
C:\Users\gamer\OneDrive\Documents\Python\python.exe
```

Virtual environment interpreter:

```text
E:\HR_Workforce_Planning_Platform\.venv\Scripts\python.exe
```

Version used:

```text
Python 3.13.7
```

## Detection Details

`Get-Command` results:

| Command | Result |
| --- | --- |
| `py` | Not found on `PATH` |
| `python` | `C:\Users\gamer\AppData\Local\Microsoft\WindowsApps\python.exe` |
| `python3` | `C:\Users\gamer\AppData\Local\Microsoft\WindowsApps\python3.exe` |
| `conda` | Not found on `PATH` |

`where.exe` results:

```text
where py      -> not found
where python  -> C:\Users\gamer\AppData\Local\Microsoft\WindowsApps\python.exe
where python3 -> C:\Users\gamer\AppData\Local\Microsoft\WindowsApps\python3.exe
where conda   -> not found
```

Microsoft Store alias files exist and are zero-length reparse points:

```text
C:\Users\gamer\AppData\Local\Microsoft\WindowsApps\python.exe
C:\Users\gamer\AppData\Local\Microsoft\WindowsApps\python3.exe
```

Python launcher executable exists but is not on `PATH`:

```text
C:\Users\gamer\AppData\Local\Programs\Python\Launcher\py.exe
```

Launcher discovery:

```text
-V:3.13 *        C:\Users\gamer\OneDrive\Documents\Python\python.exe
-V:3.12          C:\Users\gamer\Documents\Python\python.exe
-V:3.10          C:\Users\gamer\OneDrive\Documents\Python\Python310\python.exe
-V:Astral/CPython3.11.15 C:\Users\gamer\AppData\Roaming\uv\python\cpython-3.11.15-windows-x86_64-none\python.exe
-V:Astral/CPython3.10.20 E:\uv\python\cpython-3.10.20-windows-x86_64-none\python.exe
```

The `3.12` launcher entry is stale in this shell; the executable path was not present when called directly.

Conda indicators:

- `conda` command not found.
- `CONDA_PREFIX` is empty.
- `CONDA_DEFAULT_ENV` is empty.
- `C:\Users\gamer\.conda` exists, but no active Conda install was found in the checked common paths.

## Recommended Permanent Fix

Prefer Python 3.12 for this repo, or Python 3.11 if 3.12 is not available.

Recommended install action:

```powershell
winget install Python.Python.3.12
```

Or install Python 3.12 from python.org and select:

- Add Python to PATH
- Install launcher for all users or current user
- Include pip
- Include venv

After installation, reopen PowerShell and verify:

```powershell
where.exe py
where.exe python
py -3.12 --version
python --version
```

If `python` still opens the Microsoft Store, disable the Store aliases manually:

```text
Windows Settings -> Apps -> Advanced app settings -> App execution aliases
```

Turn off:

- `python.exe`
- `python3.exe`

This repo does not require `python` to be on `PATH` if `.venv\Scripts\python.exe` is used after creating the virtual environment.

