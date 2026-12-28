"""Inspect an eprj3 project with the installed JLCEDA Pro CLI.

python src/inspect_cli.py ABSOLUTE_PROJECT.eprj3 OUT_DIR [--no-previews]

Exit status describes report generation. Inspect summary.json and the detailed
DRC reports for violations. Run on a copy with no concurrent editor or writer.
"""
import argparse
import base64
from collections import Counter
import io
import json
from pathlib import Path
import shutil
import subprocess
import zipfile


def cli(*args, timeout=90):
    exe = shutil.which("lceda-pro")
    if not exe:
        raise RuntimeError("lceda-pro not found on PATH")
    result = subprocess.run(
        [exe, *args], capture_output=True, timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    raw = result.stdout.decode("utf-8-sig").strip()
    try:
        envelope = json.loads(raw)
    except ValueError as exc:
        raise RuntimeError((raw or result.stderr.decode("utf-8", "replace"))[:1200]) from exc
    if result.returncode or not envelope.get("ok"):
        raise RuntimeError(str(envelope.get("error", envelope))[:2000])
    return envelope["value"]


def invoke(sid, code, timeout=90):
    return cli("invoke", "--session", sid, "--timeout", str(timeout * 1000),
               "--code", code, timeout=timeout + 15)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


ACTIVATE = """
// A fresh headless session can reply before any project has become current.
const limit = Date.now() + 35000;
while (!await eda.dmt_Project.waitForReady(undefined, 5000)) {
    if (Date.now() > limit) throw Error('Project not ready');
    await new Promise(resolve => setTimeout(resolve, 400));
}
const control = eda.dmt_EditorControl;
const id = await control.openDocument(uuid);
if (!id || !await control.activateDocument(id) || !await control.waitForDocumentReady(id))
    throw Error('Cannot activate document ' + uuid);
const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
if (doc?.uuid !== uuid) throw Error('Unexpected active document');
"""

SCH = """
const ready = await eda.sch_Document.waitForAllDocsConsistent();
if (!ready?.ok || ready.timeout) throw Error('Schematic rendering incomplete');
const netlist = JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const drc = await eda.sch_Drc.check(true, false, true);
if (!Array.isArray(drc)) throw Error('Missing detailed schematic DRC');
return {netlist, drc};
"""

PCB = """
const netlist = JSON.parse(await eda.pcb_Net.getNetlist('JLCEDA'));
const drc = await eda.pcb_Drc.checkDetailed();
if (!Array.isArray(drc?.violations)) throw Error('Missing detailed PCB DRC');
return {netlist, drc};
"""

ENCODE = """
if (!file?.size) throw Error('Empty preview');
const bytes = new Uint8Array(await file.arrayBuffer());
let s = '';
for (let i = 0; i < bytes.length; i += 8192)
    s += String.fromCharCode(...bytes.subarray(i, i + 8192));
return btoa(s);
"""


def preview(sid, kind, folder):
    source = ("eda.sch_ManufactureData.getSvgFile('schematic')" if kind == "sch"
              else "eda.pcb_ManufactureData.getPdfFile('board', 'paged')")
    data = base64.b64decode(invoke(sid, f"const file = await {source};" + ENCODE, 60),
                            validate=True)
    if kind == "pcb":
        if not data.startswith(b"%PDF-"):
            raise ValueError("Invalid PCB PDF")
        (folder / "board.pdf").write_bytes(data)
        names=["board.pdf"]
        return names
    if data.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(data)) as package:
            pages = [package.read(f) for f in package.infolist() if f.filename.lower().endswith(".svg")]
    else:
        pages = [data]
    if not pages or any(b"<svg" not in page[:2048] for page in pages):
        raise ValueError("Invalid schematic SVG")
    names = []
    for index, content in enumerate(pages, 1):
        names.append(f"schematic-{index:02}.svg")
        (folder / names[-1]).write_bytes(content)
    return names


def documents(profile):
    # One active page gives the netlist and DRC for the entire schematic.
    pages = sorted(profile["sheets"].values(), key=lambda p: p.get("zIndex") or 0)
    for index, key in enumerate(profile["schematics"], 1):
        first = next((p for p in pages if p["schematic_uuid"] == key), None)
        if first:
            yield "sch", index, first["uuid"]
    for index, key in enumerate(profile["pcbs"], 1):
        yield "pcb", index, key


def inspect(sid, kind, uuid, folder):
    print(f"Opening {kind} {uuid}", flush=True)
    code = f"const uuid = {json.dumps(uuid)};" + ACTIVATE
    result = invoke(sid, code + (SCH if kind == "sch" else PCB), timeout=150)
    netlist, drc = result["netlist"], result["drc"]
    if not isinstance(netlist.get("components"), dict):
        raise ValueError("Unexpected JLCEDA component data")
    write_json(folder / f"{kind}_netlist.json", netlist)
    write_json(folder / f"{kind}_drc.json", drc)
    stats = {"uuid": uuid, "components": len(netlist["components"])}
    if kind == "sch":
        stats["drc"] = dict(Counter(v.get("type", "unknown") if isinstance(v, dict)
                                    else "unknown" for v in drc))
        stats["totalCount"] = len(drc)
    else:
        stats.update({k: drc.get(k) for k in ("state", "failedItems", "totalCount")})
        stats["drc"] = dict(Counter(v.get("errorType", "unknown") for v in drc["violations"]))
        if drc.get("failedItems") != 0 or drc.get("totalCount") != len(drc["violations"]):
            raise RuntimeError("Incomplete PCB DRC, see pcb_drc.json")
    print(json.dumps(stats, ensure_ascii=True), flush=True)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--no-previews", action="store_true")
    args = parser.parse_args()
    project = args.project.resolve(strict=True)
    if project.suffix.lower() != ".eprj3":
        parser.error("expected an .eprj3 file")
    profile = json.loads(project.read_text(encoding="utf-8-sig"))["profile"]
    jobs = list(documents(profile))
    if not jobs:
        parser.error("no schematic pages or boards found")
    args.output.mkdir(parents=True, exist_ok=True)
    summary = {"project": project.name, "documents": {}, "errors": [], "previewErrors": []}
    sid = None
    try:
        opened = cli("open", "--headless", "--mode", "offline", "--path", str(project))
        sid = opened["sessionId"]
        if not sid or not opened["headless"] or Path(opened["path"]).resolve() != project:
            raise RuntimeError("Unexpected CLI project or session")
        for kind, index, uuid in jobs:
            key = kind if index == 1 else f"{kind}-{index}"
            folder = args.output if index == 1 else args.output / key
            folder.mkdir(exist_ok=True)
            try:
                stats = inspect(sid, kind, uuid, folder)
                summary["documents"][key] = stats
            except Exception as exc:
                summary["errors"].append(f"{key}: {exc}")
                continue
            if not args.no_previews:
                try:
                    stats["previews"] = preview(sid, kind, folder)
                except Exception as exc:
                    summary["previewErrors"].append(f"{key}: {exc}")
    except Exception as exc:
        summary["errors"].append(str(exc))
    finally:
        if sid:
            try:
                closed = cli("session", "close", "--session", sid, "--destroy", timeout=30)
                if closed.get("status") != "closed":
                    raise RuntimeError(str(closed))
            except Exception as exc:
                summary["errors"].append(f"Closing {sid}: {exc}")
        write_json(args.output / "summary.json", summary)
    for message in summary["errors"] + summary["previewErrors"]:
        print(ascii(message))
    return int(bool(summary["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
