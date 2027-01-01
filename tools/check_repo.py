#!/usr/bin/env python3
"""Check the skills before a commit or after taking an update: safety, structure and shared code.

Usage: python3 -I tools/check_repo.py [--sync]   (--sync first copies shared/_bpyx.py into every skill)

Safety reads the code without running it. It fails on network modules, dynamic code, starting programs, deleting
files, hidden Unicode and unexpected file types. Every exception was read by hand and is listed in ALLOW
with its reason. This is a tripwire for changes, not proof that code is harmless: read the diff as well.
"""
import ast
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
MODULES = {"socket", "ssl", "http", "urllib", "urllib3", "requests", "aiohttp", "httpx", "ftplib", "smtplib",
           "telnetlib", "xmlrpc", "asyncio", "webbrowser", "ctypes", "cffi", "pickle", "marshal", "shelve", "base64",
           "codecs", "zlib", "binascii", "pty", "subprocess", "multiprocessing", "importlib", "runpy", "zipimport",
           "shutil", "winreg", "getpass", "keyring", "pip"}
NAMES = {"eval", "exec", "compile", "__import__", "globals", "breakpoint"}
ATTRS = {"popen", "startfile", "unlink", "rmtree", "rmdir", "removedirs", "putenv", "kill",
         "exec_module", "python_file_run", "url_open", "environ"}
OS_ONLY = {"system", "remove", "rename", "replace", "fork", "execv", "execve", "spawnv", "chmod", "symlink"}
ALLOW = {
    "skills/blender-core/scripts/run_in_blender.py": {
        "subprocess": "starts Blender, and wslpath under WSL", "environ": "reads BLENDER_EXE and similar settings",
        "shutil": "only which(), to find Blender"},
    "skills/blender-core/scripts/env_report.py": {"environ": "reads BAS_SKIP_GPU"},
    "skills/blender-weather-fx/scripts/precipitation.py": {"unlink": "takes objects out of its own collection, no files"},
    "skills/blender-addon-development/scripts/check_addon.py": {
        "subprocess": "starts Blender to build the add-on", "importlib": "--exercise loads the add-on you point it at",
        "exec_module": "same", "compile": "syntax check only"},
    "skills/blender-pipeline-automation/scripts/batch_process.py": {
        "importlib": "--script runs the tool you point it at", "exec_module": "same"},
    "skills/blender-creature-pipeline/scripts/creature_gate.py": {"importlib": "loads the sibling checks by name"},
    "tools/blender_cli.py": {"runpy": "stands in for the blender command", "exec": "same", "compile": "same"},
    "tests/test_creature.py": {"subprocess": "runs the tools", "environ": "sets BLENDER_EXE for them"},
}
TEXT = {".py", ".md", ".yaml", ".toml", ".txt", ".json"}
HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff\U000e0000-\U000e007f]")
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def risks(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (a.name.split(".")[0] for a in node.names if a.name.split(".")[0] in MODULES)
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in MODULES:
                yield node.module.split(".")[0]
            yield from (a.name for a in node.names if node.module == "os" and a.name in ATTRS | OS_ONLY)
        elif isinstance(node, ast.Name) and node.id in NAMES:
            yield node.id
        elif isinstance(node, ast.Attribute):
            if node.attr in ATTRS:
                yield node.attr
            elif node.attr in OS_ONLY and isinstance(node.value, ast.Name) and node.value.id == "os":
                yield "os." + node.attr


def safety(errors):
    used, count = set(), 0
    for path in sorted(p for d in ("skills", "shared", "tools", "tests") for p in (ROOT / d).rglob("*") if p.is_file()):
        rel = path.relative_to(ROOT).as_posix()
        if "__pycache__" in path.parts:
            continue
        count += 1
        if path.suffix not in TEXT:
            errors.append(f"{rel}: unexpected file type")
            continue
        try:
            text = path.read_text("utf-8")
        except UnicodeDecodeError:
            errors.append(f"{rel}: not UTF-8 text")
            continue
        if HIDDEN.search(text):
            errors.append(f"{rel}: hidden Unicode characters")
        if path.suffix == ".py":
            for name in sorted(set(risks(ast.parse(text)))):
                if name in ALLOW.get(rel, {}):
                    used.add((rel, name))
                else:
                    errors.append(f"{rel}: uses {name}, which nobody has reviewed")
    for rel, names in ALLOW.items():
        errors += [f"ALLOW lists {n} for {rel}, which no longer uses it" for n in names if (rel, n) not in used]
    return count


def structure(errors):
    core = (SKILLS / "blender-core/SKILL.md").read_text("utf-8")
    tools = {}
    skills = sorted(p for p in SKILLS.iterdir() if p.is_dir())
    for d in skills:
        entry = d / "SKILL.md"
        if not entry.is_file():
            errors.append(f"{d.name}: no SKILL.md")
            continue
        head = entry.read_text("utf-8").split("\n---\n", 1)[0]
        fields = dict(re.findall(r"^(name|description): (.+)$", head, re.M))
        desc = fields.get("description", "")
        if fields.get("name") != d.name:
            errors.append(f"{d.name}: name in the header differs from the folder")
        if not desc or len(desc) > 1024 or ": " in desc or " #" in desc:
            errors.append(f"{d.name}: description is missing, too long or breaks the YAML header")
        if f"`{d.name}`" not in core and d.name != "blender-core":
            errors.append(f"{d.name}: not listed in blender-core")
        for doc in d.rglob("*.md"):
            for link in LINK.findall(doc.read_text("utf-8")):
                if "://" not in link and not (doc.parent / link).exists():
                    errors.append(f"{doc.relative_to(ROOT)}: broken link {link}")
            for name in set(re.findall(r"`(blender-[a-z-]+)`", doc.read_text("utf-8"))):
                if not (SKILLS / name).is_dir():
                    errors.append(f"{doc.relative_to(ROOT)}: names the missing skill {name}")
        for script in d.glob("scripts/*.py"):
            if script.stem not in ("_bpyx", "run_in_blender"):
                if script.stem in tools:
                    errors.append(f"two skills ship a tool called {script.stem}")
                tools[script.stem] = d.name
                if f"`{script.stem}`" not in core:
                    errors.append(f"{script.stem}: not listed in blender-core")
    return len(skills), len(tools)


def main():
    shared = (ROOT / "shared/_bpyx.py").read_bytes()
    errors = []
    for copy in SKILLS.glob("*/scripts/_bpyx.py"):
        if copy.read_bytes() != shared:
            if "--sync" in sys.argv:
                copy.write_bytes(shared)
            else:
                errors.append(f"{copy.relative_to(ROOT)}: differs from shared/_bpyx.py (run --sync)")
    files = safety(errors)
    skills, tools = structure(errors)
    for e in errors:
        print("ERROR", e)
    print(f"{skills} skills, {tools} tools, {files} files read: {'FAIL' if errors else 'OK'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
