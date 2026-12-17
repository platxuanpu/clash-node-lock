#!/usr/bin/env python3
"""Clash Node Lock - fast entry. --gui opens the control panel."""
import sys
if len(sys.argv) > 1 and sys.argv[1] == "--gui":
    from clash_node_lock.gui import main as gm; gm()
else:
    from clash_node_lock.daemon import main; main()
