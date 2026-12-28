from inspect_cli import cli, write_json
from pathlib import Path
import sys
directory=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
results={}
for file in sorted(directory.rglob('*')):
    if file.suffix not in ('.esch2','.epcb2','.ecfg'):continue
    d=cli('format','validate','--file',file.as_posix())
    results[file.name]=dict(ok=d['ok'],summary=d['summary'],problems=d['problems'])
    print(file.name,d['summary'])
write_json(out/'format.json',results)
assert len(results)==9 and all(d['ok'] for d in results.values())
