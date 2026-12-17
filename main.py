#!/usr/bin/env python3
"""Clash Node Lock - fast entry. --gui opens the control panel."""
import sys
if len(sys.argv) > 1 and sys.argv[1] == "--gui":
    from clash_taiwan_guard.gui import main as gm; gm()
else:
    from clash_taiwan_guard.daemon import main; main()
