-- Clash Node Lock - build script
-- Creates Apple-signed .app using osacompile (bypasses Gatekeeper)

set homeDir to POSIX path of (path to home folder)
set stateFile to homeDir & ".clash-node-lock/state.json"

-- Start daemon
try
	do shell script "cd " & homeDir & "clash-node-lock && /usr/bin/python3 -m clash_node_lock > /dev/null 2>&1 &"
end try

delay 3

-- Read status
set statusText to "Loading..."
try
	set statusText to do shell script "/usr/bin/python3 -c \"
import json
from pathlib import Path
s = json.loads(Path.home().joinpath('.clash-node-lock/state.json').read_text())
print(f\\\"{s.get(\\\\\\\"status\\\\\\\",\\\\\\\"?\\\\\\\")} | {s.get(\\\\\\\"current_node\\\\\\\",\\\\\\\"-\\\\\\\")} | {s.get(\\\\\\\"current_delay_ms\\\\\\\",\\\\\\\"?\\\\\\\")}ms\\\")
\""
end try

display dialog statusText buttons {"启动", "停止", "关闭"} default button "关闭" with title "Clash Node Lock" giving up after 30
