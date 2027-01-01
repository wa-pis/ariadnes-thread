"""Run the maintained E47 module cold, guarding scientific imports by mode."""
import builtins
import runpy
import sys

original = builtins.__import__
blocked = {"tudatpy", "spiceypy"} | (set() if sys.argv[1] == "propose" else {"numpy", "scipy"})


def guarded(name, *args, **kwargs):
    if name.split(".")[0] in blocked:
        raise AssertionError("forbidden scientific import " + name)
    return original(name, *args, **kwargs)


builtins.__import__ = guarded
sys.argv = ["space_nav.research_e47", *sys.argv[1:]]
runpy.run_module("space_nav.research_e47", run_name="__main__")

assert not any(n.split('.')[0] in blocked for n in sys.modules)
