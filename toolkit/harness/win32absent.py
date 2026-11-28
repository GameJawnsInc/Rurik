"""What a Win32 library is on a machine that has none: bindable, and uncallable.

Six modules here bind a system DLL at IMPORT -- `kernel32 = ctypes.WinDLL("kernel32")`
and then a column of `argtypes` -- and off Windows `ctypes` has no `WinDLL` at all,
so the import raised `AttributeError` before the module's first function existed.
That would be fair if those modules were only Win32. They are not: `keytap.py` is
also where the pure address arithmetic lives, `hwtrap.py` the capture decoders,
`gatetrace.py` the gate verdicts, `drive_client.py` the launch refusals, and each has
a test that drives that half with fake memory and no process. On the suite's first
run off Windows (2026-11-27, a Linux container) seven such test files died at the
import, and with the bindings stubbed out every one of them passed every check. The
need was the import line and nothing behind it.

So each of the six now says, once:

    if os.name == "nt":
        _WinDLL = ctypes.WinDLL
    else:
        from win32absent import WinDLL as _WinDLL

ON WINDOWS NOTHING CHANGED, and the shape is chosen so that this can be read off the
page rather than argued: the name is `ctypes.WinDLL` itself, the same object, and
this module is never imported there -- there is no new import to fail, no wrapper in
the call path, no second definition of anything. That matters because this was
written where it could not be run on Windows. `test_win32absent.py` holds the other
half on a Windows machine: there, each module's binding must BE a `ctypes.WinDLL`.

WHAT THE STAND-IN DOES, and the one thing it must never do. It takes whatever a
module does to a library while binding it -- attribute access, `argtypes`, `restype`,
`errcheck` -- and gives back the same function object for the same name, as ctypes
does, so a declaration made at import is the one a later reader finds. And when a
function is CALLED it raises `NotWindows`, naming the library, the function and the
platform. It never returns a value. A stand-in that answered -- 0, None, an empty
table -- would turn "this cannot run here" into a measurement: `connections()` would
report that no process holds a socket, and a caller would believe it.

`NotWindows` is a `RuntimeError` and NOT an `OSError`, on purpose. Several callers
wrap a Win32 call in `except OSError` because on Windows a failed call is ordinary
weather. Off Windows it is not weather, it is the wrong machine, and it must not be
absorbed by a handler written for a closed handle.

Stdlib only. Nothing here touches ctypes.
"""
import sys


class NotWindows(RuntimeError):
    """A Win32 function was CALLED on a machine that is not Windows."""


class _Function:
    """One exported function: declarable exactly as ctypes allows, never callable."""

    def __init__(self, library, name):
        self._library = library
        self._name = name
        self.argtypes = None
        self.restype = None
        self.errcheck = None

    def __call__(self, *args, **kwargs):
        raise NotWindows(
            f"{self._library}.{self._name} is a Win32 API and this machine is "
            f"{sys.platform}. The module that bound it imports here so its pure half "
            f"can be used and tested; this call belongs to the half that needs Windows.")

    def __repr__(self):
        return f"<{self._library}.{self._name}: Win32, absent on {sys.platform}>"


class WinDLL:
    """Stands in for `ctypes.WinDLL(name, ...)` -- and for `ctypes.windll.<name>`."""

    def __init__(self, name, *args, **kwargs):
        self.__dict__["_name"] = str(name)
        self.__dict__["_functions"] = {}

    def __getattr__(self, name):
        # Dunders are how Python ASKS an object what it is (copy, pickle, inspect,
        # hasattr probes). Answering those with a function would make this look like
        # things it is not; only a plain name is an export.
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        return self._functions.setdefault(name, _Function(self._name, name))

    def __getitem__(self, name):
        return getattr(self, str(name))

    def __repr__(self):
        return f"<WinDLL {self._name!r}: absent on {sys.platform}>"
