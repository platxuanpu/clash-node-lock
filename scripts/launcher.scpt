set homeDir to POSIX path of (path to home folder)
set projDir to homeDir & "clash-node-lock/"
set binPath to projDir & "clash_node_lock/ClashNodeLockBar"

-- Compile Swift menu bar app if not exists
try
	do shell script "test -f " & binPath
on error
	-- First run: compile
	do shell script "xcrun swiftc " & projDir & "clash_node_lock/menu_bar.swift -o " & binPath & " 2>&1"
end try

-- Start Python daemon
try
	do shell script "cd " & projDir & " /usr/bin/python3 -m clash_node_lock > /dev/null 2>&1 &"
end try

-- Launch Swift menu bar app
do shell script binPath & " > /dev/null 2>&1 &"
