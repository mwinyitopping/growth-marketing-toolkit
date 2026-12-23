#!/usr/bin/env python3
"""Build the ZIP files people upload to the Claude app, Gemini and Copilot.

  python3 build-zips.py           write downloads/
  python3 build-zips.py --check   fail if downloads/ is out of date

Makes one ZIP of the whole toolkit (a plugin), one per skill, and one of the
sample data if there is an examples/ folder. downloads/gemini-copilot/ holds
each skill again with SKILL.md at the top level, which those two apps ask for. Works for any repository with
.claude-plugin/plugin.json and skills/<name>/SKILL.md. Standard library only.
"""
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "downloads"
SKIP = {"__pycache__", ".DS_Store"}


def files(folder):
    return [p for p in sorted(folder.rglob("*")) if p.is_file() and not SKIP & set(p.parts) and p.suffix != ".pyc"]


def pack(entries):
    """Fixed dates and order, so the same files always give the same ZIP."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries:
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    return buffer.getvalue()


def check_skill(folder):
    """The rules the Claude app sets for a skill."""
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    name = re.search(r"^name: *(.+)$", text, re.M)[1].strip()
    description = re.search(r"^description: *(.+)$", text, re.M)[1].strip().strip('"')
    if name != folder.name:
        sys.exit(f"{folder.name}: the folder and the name in SKILL.md must match")
    if not re.fullmatch(r"[a-z0-9-]{1,64}", name):
        sys.exit(f"{name}: use up to 64 lowercase letters, numbers and hyphens")
    if len(description) > 1024:
        sys.exit(f"{name}: the description has {len(description)} characters, the limit is 1,024")


def build():
    plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["name"]
    skills = sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))
    result, whole = {}, []
    for path in [ROOT / ".claude-plugin/plugin.json", ROOT / "LICENSE", ROOT / "README.md"]:
        whole.append((f"{plugin}/{path.relative_to(ROOT).as_posix()}", path.read_bytes()))
    for skill in skills:
        check_skill(skill)
        own = [(p.relative_to(skill.parent).as_posix(), p.read_bytes()) for p in files(skill)]
        result[f"{skill.name}.zip"] = pack(own)
        flat = [(name.split("/", 1)[1], data) for name, data in own]
        if len(flat) > 21:
            sys.exit(f"{skill.name}: Copilot Cowork takes up to 20 files next to SKILL.md")
        result[f"gemini-copilot/{skill.name}.zip"] = pack(flat)
        whole += [(f"{plugin}/skills/{name}", data) for name, data in own]
    result[f"{plugin}.zip"] = pack(whole)
    if (ROOT / "examples").is_dir():
        result["sample-data.zip"] = pack([(f"sample-data/{p.relative_to(ROOT / 'examples').as_posix()}", p.read_bytes())
                                          for p in files(ROOT / "examples") if p.suffix != ".py"])
    return result


def contents(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


if __name__ == "__main__":
    made = build()
    if "--check" in sys.argv:
        found = {p.relative_to(OUT).as_posix(): p.read_bytes() for p in OUT.rglob("*.zip")}
        old = sorted(n for n in set(made) | set(found) if n not in made or n not in found or contents(made[n]) != contents(found[n]))
        sys.exit(f"Out of date: {', '.join(old)}. Run: python3 build-zips.py" if old else 0)
    (OUT / "gemini-copilot").mkdir(parents=True, exist_ok=True)
    for path in OUT.rglob("*.zip"):
        path.unlink()
    for name, data in sorted(made.items()):
        (OUT / name).write_bytes(data)
        print(f"{name}  {len(data) / 1024:.0f} KB")
