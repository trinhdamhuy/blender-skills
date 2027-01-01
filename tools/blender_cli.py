#!/usr/bin/env python3
"""Stand-in for the `blender` command on machines that only have the `bpy` module.

The Blender skills start a Blender binary through
`run_in_blender.py`. Cloud sessions have `pip install bpy==5.3.1` instead, so:

  export BLENDER_EXE=$PWD/tools/blender_cli.py
  python3 skills/blender-core/scripts/run_in_blender.py --blend FILE --tool qa_check -- --help

Only the arguments that runner sends are supported. With a real Blender, leave
BLENDER_EXE unset or point it at that binary.
"""
import os
import runpy
import sys
import traceback

import bpy


def main():
    argv = sys.argv[1:]
    end = argv.index("--") if "--" in argv else len(argv)
    args, code = argv[:end], 0
    sys.argv = ["blender"] + argv
    i = 0
    try:
        while i < len(args):
            arg = args[i]
            i += 1
            if arg in ("-b", "--background"):
                continue
            if arg == "--factory-startup":
                bpy.ops.wm.read_factory_settings()
            elif arg == "--python-exit-code":
                code = int(args[i])
                i += 1
            elif arg == "--python-expr":
                exec(compile(args[i], "<expr>", "exec"), {"__name__": "__main__"})
                i += 1
            elif arg in ("-P", "--python"):
                path = os.path.abspath(args[i])
                i += 1
                sys.path.insert(0, os.path.dirname(path))
                runpy.run_path(path, run_name="__main__")
            elif arg.startswith("-"):
                raise SystemExit(f"blender_cli.py: unsupported argument {arg}")
            else:
                bpy.ops.wm.open_mainfile(filepath=os.path.abspath(arg))
    except Exception:
        traceback.print_exc()
        return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
