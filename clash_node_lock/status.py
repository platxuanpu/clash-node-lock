import json
from pathlib import Path
try:
    s = json.loads(Path.home().joinpath('.clash-node-lock/state.json').read_text())
    print(s.get('status','?'))
except:
    print('err')
