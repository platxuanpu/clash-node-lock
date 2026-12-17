import Cocoa
import Foundation

// ── ClashNodeLock Menu Bar App v2 ──────────────────────
// Uses NSPopover for a persistent panel that stays open when clicking buttons.
// Compile: swiftc -o ClashNodeLockBar menu_bar.swift

let STATE_FILE = NSHomeDirectory() + "/.clash-node-lock/state.json"
let PID_FILE   = NSHomeDirectory() + "/.clash-node-lock/daemon.pid"
let BAR_PID_FILE = NSHomeDirectory() + "/.clash-node-lock/menubar.pid"
let PYTHON = "/usr/bin/python3"
let REFRESH_SEC: TimeInterval = 3.0

func detectProjectDir() -> String {
    let bundlePath = Bundle.main.bundlePath
    if bundlePath.contains(".app") {
        return bundlePath + "/Contents/Resources"
    }
    return NSHomeDirectory() + "/clash-node-lock"
}
let PROJECT_DIR = detectProjectDir()

// ── 单实例保护 ──
func isAnotherInstanceRunning() -> Bool {
    if let pidStr = try? String(contentsOfFile: BAR_PID_FILE, encoding: .utf8).trimmingCharacters(in: .whitespacesAndNewlines),
       let pid = Int32(pidStr), pid > 0 {
        if kill(pid, 0) == 0 { return true }
    }
    return false
}

if isAnotherInstanceRunning() {
    print("Another instance already running, exiting.")
    exit(0)
}

try? String(ProcessInfo.processInfo.processIdentifier).write(toFile: BAR_PID_FILE, atomically: true, encoding: .utf8)

// ── Panel View Controller ──

class PanelViewController: NSViewController {
    var statusLabel: NSTextField!
    var nodeLabel: NSTextField!
    var delayLabel: NSTextField!
    var refreshButton: NSButton!
    var countryLabel: NSTextField!
    var subLabel: NSTextField!
    var countdownLabel: NSTextField!
    var nextNodeLabel: NSTextField!
    var confirmButton: NSButton!
    var daemonButton: NSButton!
    var quitButton: NSButton!
    var timer: Timer?

    override func loadView() {
        let container = NSView(frame: NSRect(x: 0, y: 0, width: 340, height: 0))
        self.view = container
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        buildUI()
        updateStatus()
        timer = Timer.scheduledTimer(timeInterval: REFRESH_SEC, target: self,
                                      selector: #selector(updateStatus), userInfo: nil, repeats: true)
        RunLoop.main.add(timer!, forMode: .common)
    }

    func makeLabel(_ title: String, bold: Bool = false) -> NSTextField {
        let f = NSTextField(labelWithString: title)
        f.font = bold ? NSFont.boldSystemFont(ofSize: 13) : NSFont.systemFont(ofSize: 13)
        f.isBezeled = false
        f.drawsBackground = false
        f.isEditable = false
        f.isSelectable = false
        f.setContentHuggingPriority(.defaultHigh, for: .horizontal)
        return f
    }

    func makeButton(_ title: String, action: Selector, key: String = "") -> NSButton {
        let b = NSButton(title: title, target: self, action: action)
        b.bezelStyle = .rounded
        b.font = NSFont.systemFont(ofSize: 13)
        if !key.isEmpty { b.keyEquivalent = key }
        return b
    }

    func buildUI() {
        let container = self.view
        container.translatesAutoresizingMaskIntoConstraints = false

        var views: [NSView] = []
        var constraints: [NSLayoutConstraint] = []

        func addRow(_ view: NSView, topAnchor: NSLayoutYAxisAnchor, spacing: CGFloat = 8) {
            view.translatesAutoresizingMaskIntoConstraints = false
            container.addSubview(view)
            constraints.append(view.topAnchor.constraint(equalTo: topAnchor, constant: spacing))
            constraints.append(view.leadingAnchor.constraint(equalTo: container.leadingAnchor, constant: 16))
            constraints.append(view.trailingAnchor.constraint(equalTo: container.trailingAnchor, constant: -16))
            views.append(view)
        }

        let topGuide = container.topAnchor

        statusLabel = makeLabel("检测中...", bold: true)
        addRow(statusLabel, topAnchor: topGuide, spacing: 14)

        nodeLabel = makeLabel("节点: -")
        addRow(nodeLabel, topAnchor: statusLabel.bottomAnchor)

        // Delay row: label + refresh button
        delayLabel = makeLabel("延迟: -")
        refreshButton = makeButton("🔄", action: #selector(refreshDelay))
        refreshButton.controlSize = .small
        refreshButton.bezelStyle = .inline

        let delayRow = NSView()
        delayRow.translatesAutoresizingMaskIntoConstraints = false
        delayRow.addSubview(delayLabel)
        delayRow.addSubview(refreshButton)
        delayLabel.translatesAutoresizingMaskIntoConstraints = false
        refreshButton.translatesAutoresizingMaskIntoConstraints = false
        delayRow.addConstraints([
            delayLabel.leadingAnchor.constraint(equalTo: delayRow.leadingAnchor),
            delayLabel.centerYAnchor.constraint(equalTo: delayRow.centerYAnchor),
            refreshButton.leadingAnchor.constraint(equalTo: delayLabel.trailingAnchor, constant: 8),
            refreshButton.centerYAnchor.constraint(equalTo: delayRow.centerYAnchor),
            refreshButton.trailingAnchor.constraint(lessThanOrEqualTo: delayRow.trailingAnchor),
            delayRow.heightAnchor.constraint(equalToConstant: 28),
        ])
        addRow(delayRow, topAnchor: nodeLabel.bottomAnchor)

        countryLabel = makeLabel("出口: -")
        addRow(countryLabel, topAnchor: delayRow.bottomAnchor)

        subLabel = makeLabel("订阅: 未知")
        addRow(subLabel, topAnchor: countryLabel.bottomAnchor)

        // Separator
        let sep1 = NSBox()
        sep1.boxType = .separator
        addRow(sep1, topAnchor: subLabel.bottomAnchor, spacing: 10)

        // Switch section (hidden when not needs_switch)
        countdownLabel = makeLabel("")
        countdownLabel.isHidden = true
        addRow(countdownLabel, topAnchor: sep1.bottomAnchor)

        nextNodeLabel = makeLabel("")
        nextNodeLabel.isHidden = true
        addRow(nextNodeLabel, topAnchor: countdownLabel.bottomAnchor)

        confirmButton = makeButton("✅ 确认切换", action: #selector(confirmSwitch), key: "\r")
        confirmButton.isHidden = true
        addRow(confirmButton, topAnchor: nextNodeLabel.bottomAnchor)

        // Separator
        let sep2 = NSBox()
        sep2.boxType = .separator
        addRow(sep2, topAnchor: confirmButton.bottomAnchor, spacing: 10)

        daemonButton = makeButton("▶ 启动守护", action: #selector(toggleDaemon))
        addRow(daemonButton, topAnchor: sep2.bottomAnchor)

        quitButton = makeButton("退出", action: #selector(quitApp), key: "q")
        addRow(quitButton, topAnchor: daemonButton.bottomAnchor)

        // Pin container bottom to quit button bottom + padding
        constraints.append(quitButton.bottomAnchor.constraint(equalTo: container.bottomAnchor, constant: -14))
        constraints.append(container.widthAnchor.constraint(equalToConstant: 340))

        NSLayoutConstraint.activate(constraints)
    }

    @objc func quitApp() {
        try? FileManager.default.removeItem(atPath: BAR_PID_FILE)
        NSApplication.shared.terminate(nil)
    }

    func isDaemonRunning() -> Bool {
        guard let pidStr = try? String(contentsOfFile: PID_FILE, encoding: .utf8).trimmingCharacters(in: .whitespacesAndNewlines),
              let pid = Int32(pidStr) else { return false }
        return kill(pid, 0) == 0
    }

    @objc func toggleDaemon() {
        if isDaemonRunning() {
            if let pidStr = try? String(contentsOfFile: PID_FILE, encoding: .utf8).trimmingCharacters(in: .whitespacesAndNewlines),
               let pid = Int32(pidStr) {
                kill(pid, SIGTERM)
            }
        } else {
            startDaemon()
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { self.updateStatus() }
    }

    func startDaemon() {
        let task = Process()
        task.launchPath = PYTHON
        task.arguments = ["-m", "clash_node_lock"]
        task.currentDirectoryPath = PROJECT_DIR
        var env = ProcessInfo.processInfo.environment
        env["PYTHONPATH"] = PROJECT_DIR
        task.environment = env
        task.standardOutput = FileHandle.nullDevice
        task.standardError = FileHandle.nullDevice
        try? task.run()
    }

    @objc func confirmSwitch() {
        guard let data = try? Data(contentsOf: URL(fileURLWithPath: STATE_FILE)),
              var json = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return }
        json["confirmed"] = true
        if let out = try? JSONSerialization.data(withJSONObject: json, options: [.prettyPrinted]) {
            try? out.write(to: URL(fileURLWithPath: STATE_FILE))
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.0) { self.updateStatus() }
    }

    @objc func refreshDelay() {
        refreshButton.title = "⏳"
        let script = """
        import json, sys, time
        sys.path.insert(0, "\(PROJECT_DIR)")
        from clash_node_lock.mihomo import MihomoClient
        from clash_node_lock.checker import get_group_name, DELAY_TEST_URL
        client = MihomoClient()
        gn = get_group_name()
        delays = client.test_delays(gn, DELAY_TEST_URL)
        from pathlib import Path
        sf = Path.home() / '.clash-node-lock/state.json'
        s = json.loads(sf.read_text())
        cur = s.get('current_node','')
        if cur in delays:
            s['current_delay_ms'] = delays[cur]
        else:
            s['current_delay_ms'] = 0
        s['all_delays'] = {k: v for k, v in delays.items() if isinstance(v, int) and v > 0}
        s['last_refresh'] = time.time()
        json.dump(s, open(sf, 'w'), ensure_ascii=False, indent=2)
        print('OK')
        """
        let task = Process()
        task.launchPath = PYTHON
        task.arguments = ["-c", script]
        task.currentDirectoryPath = PROJECT_DIR
        var env = ProcessInfo.processInfo.environment
        env["PYTHONPATH"] = PROJECT_DIR
        task.environment = env
        task.standardOutput = FileHandle.nullDevice
        task.standardError = FileHandle.nullDevice
        try? task.run()

        DispatchQueue.main.asyncAfter(deadline: .now() + 5.0) {
            self.refreshButton.title = "🔄"
            self.updateStatus()
        }
    }

    @objc func updateStatus() {
        guard let data = try? Data(contentsOf: URL(fileURLWithPath: STATE_FILE)),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            statusLabel.stringValue = "等待守护进程..."
            return
        }

        let status = json["status"] as? String ?? "?"
        let node = json["current_node"] as? String ?? "-"
        let delay = json["current_delay_ms"] as? Int
        let country = json["last_verified_country"] as? String ?? "-"
        let sub = json["subscription_name"] as? String ?? "未知"

        switch status {
        case "ok":          statusLabel.stringValue = "✅ 线路正常"
        case "needs_switch": statusLabel.stringValue = "⚠️ 需要切换"
        case "switched":     statusLabel.stringValue = "🔄 已切换"
        case "error":        statusLabel.stringValue = "❌ 错误"
        default:             statusLabel.stringValue = "状态: \(status)"
        }

        nodeLabel.stringValue = "节点: \(node)"
        delayLabel.stringValue = delay.map { "延迟: \($0)ms" } ?? "延迟: -"
        countryLabel.stringValue = "出口: \(country)"
        subLabel.stringValue = "订阅: \(sub)"

        if status == "needs_switch" {
            let proposed = json["proposed_node"] as? String ?? "-"
            let since = json["needs_switch_since"] as? Double ?? 0
            let timeout = json["auto_switch_timeout_s"] as? Double ?? 600
            let elapsed = Date().timeIntervalSince1970 - since
            let remaining = max(0, timeout - elapsed)
            let mins = Int(remaining) / 60
            let secs = Int(remaining) % 60

            countdownLabel.isHidden = false
            countdownLabel.stringValue = "⏱ 自动切换: \(mins)分\(secs)秒后"
            nextNodeLabel.isHidden = false
            nextNodeLabel.stringValue = "下一个: \(proposed)"
            confirmButton.isHidden = false
        } else {
            countdownLabel.isHidden = true
            nextNodeLabel.isHidden = true
            confirmButton.isHidden = true
        }

        let running = isDaemonRunning()
        daemonButton.title = running ? "⏹ 停止守护" : "▶ 启动守护"
    }
}

// ── App Delegate ──

class AppDelegate: NSObject, NSApplicationDelegate {
    var statusItem: NSStatusItem!
    var popover: NSPopover!
    var panelVC: PanelViewController!
    var eventMonitor: Any?

    func applicationDidFinishLaunching(_ notification: Notification) {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        if let button = statusItem.button {
            button.title = "🔒"
            button.font = NSFont.systemFont(ofSize: 14)
            button.target = self
            button.action = #selector(togglePopover)
        }

        panelVC = PanelViewController()
        popover = NSPopover()
        popover.contentSize = NSSize(width: 340, height: 380)
        popover.behavior = .transient
        popover.contentViewController = panelVC

        // Close popover when clicking outside
        eventMonitor = NSEvent.addGlobalMonitorForEvents(matching: [.leftMouseDown, .rightMouseDown]) { [weak self] event in
            if self?.popover.isShown == true {
                self?.popover.performClose(nil)
            }
        }
    }

    @objc func togglePopover() {
        if popover.isShown {
            popover.performClose(nil)
        } else {
            if let button = statusItem.button {
                popover.show(relativeTo: button.bounds, of: button, preferredEdge: .minY)
                popover.contentViewController?.view.window?.makeKey()
            }
        }
    }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.accessory)
app.run()
