# coding: utf-8
"""把 examples 下所有 demo 各渲染一张截图，输出到 examples/screenshots/。

用途：README 里的图不该靠手工截，改控件或换主题后跑一遍就同步了。

    python tools/render_demos.py
"""
import os
import sys

os.environ.pop('QT_QPA_PLATFORM', None)      # offscreen 下 drawText 不出字
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'examples'))

from PyQt5.QtWidgets import QApplication

from demo_kit import grab       # noqa: E402

# (模块名, 窗口类名, 主题, 输出文件名)；主题在各 demo 里也各自声明了 THEME
DEMOS = [
    ('01_line_monitor', 'LineMonitor', 'dark', '01_line_monitor.png'),
    ('02_machine_panel', 'MachinePanel', 'light', '02_machine_panel.png'),
    ('03_tank_farm', 'TankFarm', 'dark', '03_tank_farm.png'),
    ('04_vibration_monitor', 'VibrationMonitor', 'light', '04_vibration_monitor.png'),
    ('05_pulse_dashboard', 'PulseDashboard', 'light', '05_pulse_dashboard.png'),
    ('06_signal_bench', 'SignalBench', 'light', '06_signal_bench.png'),
    ('07_scope_station', 'ScopeStation', 'light', '07_scope_station.png'),
    ('08_trigger_capture', 'TriggerCapture', 'light', '08_trigger_capture.png'),
    ('09_host_shell', 'HostShellDemo', 'light', '09_host_shell.png'),
    ('10_shells', 'MenuShellDemo', 'light', '10_menu_shell.png'),
    ('10_shells', 'ToolBarDemo', 'light', '11_toolbar_shell.png'),
    ('10_shells', 'DockShellDemo', 'light', '12_dock_shell.png'),
    ('10_shells', 'StudioShellDemo', 'light', '13_studio_shell.png'),
    ('10_shells', 'TrayShellDemo', 'light', '14_tray_shell.png'),
]

OUT = os.path.join(ROOT, 'examples', 'screenshots')


def main():
    app = QApplication(sys.argv)
    from pulseui import Theme, setTheme

    themes = {'dark': Theme.DARK, 'light': Theme.LIGHT}
    if not os.path.isdir(OUT):
        os.makedirs(OUT)

    for module_name, class_name, theme, png in DEMOS:
        setTheme(themes[theme])           # 主题先设，再建窗口
        module = __import__(module_name)
        window = getattr(module, class_name)()
        if hasattr(window, '_timer'):
            window._timer.stop()
        path = grab(window, os.path.join(OUT, png), ticks=2)
        print('%s  %dx%d  %d KB' % (path, window.width(), window.height(),
                                    os.path.getsize(path) // 1024))


if __name__ == '__main__':
    main()

