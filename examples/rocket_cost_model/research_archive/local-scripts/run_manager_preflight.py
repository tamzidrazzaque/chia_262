import json
import sys
from pathlib import Path
from saturn_spec.platform import preflight
platform, output = sys.argv[1:]
out = Path(output)
if out.exists():
    raise SystemExit('receipt output already exists')
value = preflight(platform)
out.write_text(json.dumps(value, indent=2) + '\n')
print(json.dumps(value['worker'], sort_keys=True))
