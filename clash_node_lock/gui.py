"""Clash Node Lock — terminal status display."""
import json, os, signal, subprocess, sys, time
from pathlib import Path

S = Path.home() / ".clash-node-lock/state.json"
P = Path.home() / ".clash-node-lock/daemon.pid"

def running():
    try: os.kill(int(P.read_text().strip()), 0); return True
    except: return False

def status():
    try:
        d = json.loads(S.read_text())
        st, node, delay, ip = d.get("status","?"), d.get("current_node","-"), d.get("current_delay_ms","?"), d.get("last_verified_country","?")
        r = "RUNNING" if running() else "STOPPED"
        return f"{r} | {st} | {node} | {delay}ms | {ip}"
    except: return "STOPPED | waiting..."

def notify(msg):
    subprocess.run(["osascript", "-e", 
        f'display notification "{msg}" with title "Clash Node Lock" sound name "default"'],
        capture_output=True)

def main():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("action", nargs="?", default="status", choices=["status","start","stop","watch"])
    a = p.parse_args()
    
    if a.action == "start":
        if running(): print("Already running"); return
        subprocess.Popen([sys.executable, "-m", "clash_node_lock"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        print("Started:", status())
    elif a.action == "stop":
        try: os.kill(int(P.read_text().strip()), signal.SIGTERM); print("Stopped")
        except: print("Not running")
    elif a.action == "watch":
        print("Watching... Ctrl+C to exit")
        while True:
            s = status()
            print(f"\r{s}", end="", flush=True)
            time.sleep(3)
    else:
        print(status())
        notify(status())

if __name__ == "__main__":
    main()
