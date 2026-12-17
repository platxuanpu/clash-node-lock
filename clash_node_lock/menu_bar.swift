import Cocoa
import Foundation

// ── ClashNodeLock Menu Bar App ──────────────────────
// Shows node status in macOS menu bar, controls Python daemon.
// Compile: swiftc -o ClashNodeLockBar menu_bar.swift

let STATE_FILE = NSHomeDirectory() + "/.clash-node-lock/state.json"
let PID_FILE   = NSHomeDirectory() + "/.clash-node-lock/daemon.pid"
let BAR_PID_FILE = NSHomeDirectory() + "/.clash-node-lock/menubar.pid"
let PROJECT_DIR = NSHomeDirectory() + "/clash-node-lock"
let PYTHON = "/usr/bin/python3"
let REFRESH_SEC: TimeInterval = 3.0

// ── 单实例保护 ──
func isAnotherInstanceRunning() -> Bool {
    if let pidStr = try? String(contentsOfFile: BAR_PID_FILE, encoding: .utf8).trimmingCharacters(in: .whitespacesAndNewlines),
       let pid = Int32(pidStr), pid > 0 {
        // Check if process exists AND is our menu bar app
        if kill(pid, 0) == 0 { return true }
    }
    return false
}

if isAnotherInstanceRunning() {
    print("Another instance already running, exiting.")
    exit(0)
}

// Write our PID
try? String(ProcessInfo.processInfo.processIdentifier).write(toFile: BAR_PID_FILE, atomically: true, encoding: .utf8)

class AppDelegate: NSObject, NSApplicationDelegate {
    var statusItem: NSStatusItem!
    var menu: NSMenu!
    var statusLabel: NSMenuItem!
    var nodeLabel: NSMenuItem!
    var delayLabel: NSMenuItem!
    var countryLabel: NSMenuItem!
    var controlItem: NSMenuItem!
    var timer: Timer?

    func applicationDidFinishLaunching(_ notification: Notification) {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        if let button = statusItem.button {
            button.title = "🔒"
            button.font = NSFont.systemFont(ofSize: 14)
        }

        menu = NSMenu()
        
        // Status section
        statusLabel = NSMenuItem(title: "检测中...", action: nil, keyEquivalent: "")
        statusLabel.isEnabled = false
        menu.addItem(statusLabel)
        
        nodeLabel = NSMenuItem(title: "", action: nil, keyEquivalent: "")
        nodeLabel.isEnabled = false
        menu.addItem(nodeLabel)
        
        delayLabel = NSMenuItem(title: "", action: nil, keyEquivalent: "")
        delayLabel.isEnabled = false
        menu.addItem(delayLabel)
        
        countryLabel = NSMenuItem(title: "", action: nil, keyEquivalent: "")
        countryLabel.isEnabled = false
        menu.addItem(countryLabel)
        
        menu.addItem(NSMenuItem.separator())
        
        // Control
        controlItem = NSMenuItem(title: "▶ 启动守护", action: #selector(toggleDaemon), keyEquivalent: "")
        controlItem.target = self
        menu.addItem(controlItem)
        
        // GUI
        let guiItem = NSMenuItem(title: "打开控制面板", action: #selector(openGUI), keyEquivalent: "")
        guiItem.target = self
        menu.addItem(guiItem)
        
        menu.addItem(NSMenuItem.separator())
        menu.addItem(NSMenuItem(title: "退出", action: #selector(quitApp), keyEquivalent: "q"))
        
        statusItem.menu = menu
        
        updateStatus()
        timer = Timer.scheduledTimer(timeInterval: REFRESH_SEC, target: self,
                                      selector: #selector(updateStatus), userInfo: nil, repeats: true)
    }
    
    @objc func quitApp() {
        // Clean up PID file before quitting
        try? FileManager.default.removeItem(atPath: BAR_PID_FILE)
        NSApplication.shared.terminate(nil)
    }

    @objc func updateStatus() {
        guard let data = try? Data(contentsOf: URL(fileURLWithPath: STATE_FILE)),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            DispatchQueue.main.async {
                self.statusLabel.title = "等待守护进程..."
            }
            return
        }
        
        let status = json["status"] as? String ?? "?"
        let node = json["current_node"] as? String ?? "-"
        let delay = json["current_delay_ms"] as? Int
        let country = json["last_verified_country"] as? String ?? "-"
        
        DispatchQueue.main.async {
            switch status {
            case "ok":          self.statusLabel.title = "✅ 线路正常"
            case "needs_switch": self.statusLabel.title = "⚠️ 需要切换"
            case "switched":     self.statusLabel.title = "🔄 已切换"
            default:             self.statusLabel.title = "状态: \(status)"
            }
            
            self.nodeLabel.title = "节点: \(node)"
            self.delayLabel.title = delay.map { "延迟: \($0)ms" } ?? "延迟: -"
            self.countryLabel.title = "出口 IP: \(country)"
            
            if let btn = self.statusItem.button {
                btn.title = status == "ok" ? "🔒" : "⚠️"
            }
            
            // Update start/stop button
            let running = self.isDaemonRunning()
            self.controlItem.title = running ? "⏹ 停止守护" : "▶ 启动守护"
        }
    }
    
    func isDaemonRunning() -> Bool {
        guard let pidStr = try? String(contentsOfFile: PID_FILE, encoding: .utf8).trimmingCharacters(in: .whitespacesAndNewlines),
              let pid = Int32(pidStr) else { return false }
        return kill(pid, 0) == 0
    }
    
    @objc func toggleDaemon() {
        if isDaemonRunning() {
            // Stop
            guard let pidStr = try? String(contentsOfFile: PID_FILE, encoding: .utf8).trimmingCharacters(in: .whitespacesAndNewlines),
                  let pid = Int32(pidStr) else { return }
            kill(pid, SIGTERM)
        } else {
            // Start
            let task = Process()
            task.launchPath = PYTHON
            task.arguments = ["-m", "clash_node_lock"]
            task.currentDirectoryPath = PROJECT_DIR
            task.standardOutput = FileHandle.nullDevice
            task.standardError = FileHandle.nullDevice
            try? task.run()
        }
    }
    
    @objc func openGUI() {
        // Show native NSAlert directly (has window server access from menu bar app)
        DispatchQueue.main.async {
            let alert = NSAlert()
            alert.messageText = "Clash Node Lock 控制面板"
            
            // Read status
            var running = "STOPPED"
            if self.isDaemonRunning() { running = "RUNNING" }
            
            var st = "?", node = "-", delay = "-", ip = "-"
            if let data = try? Data(contentsOf: URL(fileURLWithPath: STATE_FILE)),
               let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
                st = json["status"] as? String ?? "?"
                node = json["current_node"] as? String ?? "-"
                delay = String(describing: json["current_delay_ms"] ?? "-")
                ip = json["last_verified_country"] as? String ?? "-"
            }
            
            alert.informativeText = """
            守护进程: \(running)
            状态: \(st)
            节点: \(node)
            延迟: \(delay)ms
            出口 IP: \(ip)
            """
            alert.alertStyle = .informational
            alert.addButton(withTitle: "▶ 启动守护")
            alert.addButton(withTitle: "⏹ 停止守护")
            alert.addButton(withTitle: "关闭")
            
            let response = alert.runModal()
            if response == .alertFirstButtonReturn {
                // Start daemon
                if !self.isDaemonRunning() {
                    self.startDaemon()
                }
            } else if response == .alertSecondButtonReturn {
                // Stop daemon
                self.stopDaemon()
            }
        }
    }
    
    func startDaemon() {
        let task = Process()
        task.launchPath = PYTHON
        task.arguments = ["-m", "clash_node_lock"]
        task.currentDirectoryPath = PROJECT_DIR
        task.standardOutput = FileHandle.nullDevice
        task.standardError = FileHandle.nullDevice
        try? task.run()
    }
    
    func stopDaemon() {
        if isDaemonRunning() {
            if let pidStr = try? String(contentsOfFile: PID_FILE, encoding: .utf8).trimmingCharacters(in: .whitespacesAndNewlines),
               let pid = Int32(pidStr) {
                kill(pid, SIGTERM)
            }
        }
    }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.accessory)  // No Dock icon, menu bar only
app.run()