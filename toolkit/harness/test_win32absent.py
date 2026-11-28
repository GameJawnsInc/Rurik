"""The Win32 stand-in, and the six modules that import everywhere because of it.

    python toolkit/harness/test_win32absent.py

Six modules bind a system DLL at IMPORT. Off Windows `ctypes` has no `WinDLL`, so the
import raised, and it took each module's pure half with it: on the suite's first run
off Windows (2026-11-27) seven test files died there that pass every check once the
binding line is out of the way. `win32absent.py` is what the name is bound to where
there is no Win32. This file holds the three things that could make that a mistake.

  1. THE STAND-IN ANSWERS. The one thing it must never do: a function that returned
     0, None or an empty table would turn "this cannot run here" into a measurement.
     Section 1 calls one and requires the refusal -- by name, and NOT as an OSError,
     because callers wrap Win32 calls in `except OSError` and would absorb it.
  2. THE GUARD ROTS. A seventh binding added to one of these modules without the
     guard puts the import back where it was. Section 2 reads each module's syntax
     tree: at module scope `ctypes.WinDLL` and `ctypes.windll` may appear only under
     `if os.name == "nt":`, and the other arm must take the stand-in. Two controls,
     because a reader that flags nothing passes the same check.
  3. WINDOWS CHANGED. This was written on Linux and could not be run on Windows. So
     section 3 says, on each platform, what the bound libraries must BE: off Windows
     the stand-in; ON WINDOWS a real `ctypes.WinDLL`, every one of nine, and
     `tcptable.connections()` must return a list there and REFUSE here. The Windows
     arm is the half that matters and it first runs on the owner's machine.

Stdlib only, no vault, no socket, no client.
"""
import ast
import ctypes
import os
import sys
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLKIT = os.path.dirname(HERE)
for _p in (os.path.join(TOOLKIT, "clientscan"), TOOLKIT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import checks                                                # noqa: E402
import win32absent                                           # noqa: E402

# 29, measured 2026-11-27 on Linux. Every check runs on every platform -- section 3
# changes what it REQUIRES by platform, never whether it asks -- so the count is the
# same on Windows, where it has not yet been run.
LEDGER = checks.Ledger("win32absent: bindable, uncallable, and absent on Windows",
                       floor=29)

ON_WINDOWS = os.name == "nt"

# module file (relative to toolkit/) -> the names it binds a library to at import
MODULES = {
    "harness/keytap.py": ("kernel32",),
    "harness/tcptable.py": ("_iphlpapi",),
    "harness/drive_client.py": ("user32", "kernel32"),
    "harness/portclaim.py": ("kernel32", "ntdll", "shell32"),
    "clientscan/hwtrap.py": ("kernel32",),
    "clientscan/gatetrace.py": ("k32",),
}


def is_nt_test(node):
    """True for the expression `os.name == "nt"`."""
    return (isinstance(node, ast.Compare) and len(node.ops) == 1
            and isinstance(node.ops[0], ast.Eq)
            and isinstance(node.left, ast.Attribute) and node.left.attr == "name"
            and isinstance(node.left.value, ast.Name) and node.left.value.id == "os"
            and isinstance(node.comparators[0], ast.Constant)
            and node.comparators[0].value == "nt")


def win32_refs(node):
    """`ctypes.WinDLL` / `ctypes.windll` references under `node`, not inside a def."""
    out, stack = [], [node]
    while stack:
        cur = stack.pop()
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue                    # run-time, not import-time: not this file's subject
        if (isinstance(cur, ast.Attribute) and cur.attr in ("WinDLL", "windll")
                and isinstance(cur.value, ast.Name) and cur.value.id == "ctypes"):
            out.append(cur.lineno)
        stack.extend(ast.iter_child_nodes(cur))
    return sorted(out)


def audit(src):
    """(unguarded_lines, guards, guards_with_standin) for one module's source.

    A guard is a module-level `if os.name == "nt":`. Everything Win32 that runs at
    import must be in such a guard's BODY; its else arm must import from win32absent.
    """
    unguarded, guards, with_standin = [], 0, 0
    for stmt in ast.parse(src).body:
        if isinstance(stmt, ast.If) and is_nt_test(stmt.test):
            guards += 1
            for other in stmt.orelse:
                unguarded += win32_refs(other)
            if any(isinstance(n, ast.ImportFrom) and n.module == "win32absent"
                   for o in stmt.orelse for n in ast.walk(o)):
                with_standin += 1
        else:
            unguarded += win32_refs(stmt)
    return unguarded, guards, with_standin


def section_standin():
    print("1. the stand-in binds like a library and never answers like one")
    dll = win32absent.WinDLL("kernel32", use_last_error=True)
    fn = dll.OpenProcess
    LEDGER.ok(dll.OpenProcess is fn and dll["OpenProcess"] is fn,
              "the same name gives the SAME function object, by attribute or by item",
              "as ctypes does -- a declaration made at import must be the one a later "
              "reader finds, not one set on an object nobody kept")
    fn.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    fn.restype = wintypes.HANDLE
    LEDGER.ok(dll.OpenProcess.argtypes == [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
              and dll.OpenProcess.restype is wintypes.HANDLE
              and dll.CloseHandle.argtypes is None,
              "argtypes and restype are taken and kept, per function")
    LEDGER.ok(win32absent.WinDLL("ntdll").OpenProcess is not fn,
              "and two libraries do not share a function of the same name")

    raised, absorbed, answer = None, False, "nothing came back"
    try:
        try:
            answer = fn(0x0400, False, 1234)
        except OSError:
            absorbed = True
    except win32absent.NotWindows as exc:
        raised = str(exc)
    LEDGER.ok(raised is not None and answer == "nothing came back",
              "CALLING one raises NotWindows and returns nothing",
              "a stand-in that answered would turn `cannot run here` into a reading")
    LEDGER.ok(not absorbed and not issubclass(win32absent.NotWindows, OSError),
              "and an `except OSError` around the call does NOT absorb it",
              "callers wrap Win32 calls in that handler because on Windows a failed "
              "call is weather; the wrong machine is not weather")
    LEDGER.ok(raised is not None and "kernel32.OpenProcess" in raised
              and sys.platform in raised,
              "the refusal names the library, the function and this platform",
              (raised or "")[:90])
    LEDGER.ok(not hasattr(dll, "__wrapped__") and not hasattr(dll, "__len__"),
              "a dunder lookup is an AttributeError, not an export called `__len__`",
              "that is how Python asks an object what it is")


def section_guard():
    print("\n2. at import, Win32 appears only under `if os.name == \"nt\":`")
    for rel, names in MODULES.items():
        with open(os.path.join(TOOLKIT, rel), encoding="utf-8") as fh:
            unguarded, guards, with_standin = audit(fh.read())
        LEDGER.ok(not unguarded and guards >= 1 and with_standin == guards,
                  f"{rel}: every import-time binding is guarded, and the other arm "
                  f"takes the stand-in",
                  f"unguarded at line(s) {unguarded}; {guards} guard(s), "
                  f"{with_standin} with win32absent in the else arm")

    bad = 'import ctypes, os\nk = ctypes.WinDLL("kernel32")\n'
    LEDGER.ok(audit(bad)[0] == [2],
              "CONTROL: an unguarded module-level binding IS flagged, with its line",
              f"{audit(bad)[0]} -- a reader that flags nothing passes the six above")
    swapped = ('import ctypes, os\nif os.name == "nt":\n    from win32absent import '
               'WinDLL as W\nelse:\n    W = ctypes.WinDLL\n')
    LEDGER.ok(audit(swapped)[0] == [5] and audit(swapped)[2] == 0,
              "CONTROL: the two arms the wrong way round are flagged too",
              f"{audit(swapped)} -- the binding is in the arm that runs OFF Windows")
    inside = ('import ctypes, os\ndef load():\n    return ctypes.WinDLL("x.dll")\n')
    LEDGER.ok(audit(inside)[0] == [],
              "CONTROL: a binding inside a function is not import-time and is not "
              "this check's business",
              "wirecapture's WinDivert loader is exactly that shape")


def section_modules():
    where = "Windows" if ON_WINDOWS else sys.platform
    want = ctypes.WinDLL if ON_WINDOWS else win32absent.WinDLL
    print(f"\n3. the six modules import on {where}, and their libraries are "
          f"{want.__module__}.{want.__name__}")
    loaded = {}
    for rel, names in MODULES.items():
        name = os.path.basename(rel)[:-3]
        try:
            mod = __import__(name)
            err = ""
        except BaseException as exc:                             # noqa: BLE001
            mod, err = None, f"{type(exc).__name__}: {exc}"
        loaded[name] = mod
        LEDGER.ok(mod is not None, f"{rel} imports", err[:120])
        libs = [getattr(mod, n, None) for n in names] if mod else []
        LEDGER.ok(bool(libs) and all(isinstance(lib, want) for lib in libs),
                  f"and {', '.join(names)} "
                  + ("is" if len(names) == 1 else "are")
                  + (" a real ctypes.WinDLL" if ON_WINDOWS else " the stand-in"),
                  f"{[type(lib).__name__ for lib in libs]} -- on Windows the guard "
                  f"must hand back ctypes' own class, untouched")

    tcptable = loaded.get("tcptable")
    got, refused = None, False
    try:
        got = tcptable.connections() if tcptable else None
    except win32absent.NotWindows:
        refused = True
    if ON_WINDOWS:
        LEDGER.ok(isinstance(got, list),
                  "tcptable.connections() returns the table: the call is real here",
                  f"{type(got).__name__}")
    else:
        LEDGER.ok(refused and got is None,
                  "tcptable.connections() REFUSES here rather than returning a table",
                  "it is documented never to raise on a transient failure; an empty "
                  "list off Windows would read as `no process holds a socket`")


def main():
    section_standin()
    section_guard()
    section_modules()
    return LEDGER.verdict()


if __name__ == "__main__":
    sys.exit(main())
