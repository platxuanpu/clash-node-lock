"""
Clash Taiwan Guardian —— 确保 Clash Verge 线路固定在台湾节点的守护进程。

- 每 5 分钟自动检查一次线路
- 节点非台湾或质量差时 macOS 系统通知
- 10 分钟内未确认自动切换
- 常驻后台运行，不依赖任何外部调度器
"""

from clash_taiwan_guard.daemon import main

if __name__ == "__main__":
    main()