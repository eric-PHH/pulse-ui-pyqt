# coding: utf-8
"""示例 demo 的冒烟测试：建窗口、跑若干次心跳、渲染一遍。

自绘控件在 paintEvent 里抛异常时 PyQt5 会直接 abort，光 import 或者构造函数化
发现不了，所以这里每个 demo 都要真渲染一次。

    python tools/smoke_test_demos.py
"""
import os
import sys
import traceback

os.environ.pop('QT_QPA_PLATFORM', None)      # offscreen 下 drawText 不出字
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'examples'))

from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import QApplication

DEMOS = [
    ('01_line_monitor', 'LineMonitor', 'dark'),
    ('02_machine_panel', 'MachinePanel', 'light'),
    ('03_tank_farm', 'TankFarm', 'dark'),
    ('04_vibration_monitor', 'VibrationMonitor', 'light'),
    ('05_pulse_dashboard', 'PulseDashboard', 'light'),
    ('06_signal_bench', 'SignalBench', 'light'),
    ('07_scope_station', 'ScopeStation', 'light'),
    ('08_trigger_capture', 'TriggerCapture', 'light'),
    ('09_host_shell', 'HostShellDemo', 'light'),
    ('10_shells', 'MenuShellDemo', 'light'),
    ('10_shells', 'ToolBarDemo', 'light'),
    ('10_shells', 'DockShellDemo', 'light'),
    ('10_shells', 'StudioShellDemo', 'light'),
    ('10_shells', 'TrayShellDemo', 'light'),
]


def main():
    app = QApplication(sys.argv)
    from pulseui import Theme, setTheme

    themes = {'dark': Theme.DARK, 'light': Theme.LIGHT}
    ok, fail = [], []

    for module_name, class_name, theme in DEMOS:
        try:
            setTheme(themes[theme])
            module = __import__(module_name)
            window = getattr(module, class_name)()
            if hasattr(window, '_timer'):
                window._timer.stop()
            for _ in range(20):               # 心跳 20 次，模拟跑一会儿
                if hasattr(window, '_tick'):
                    window._tick()
                app.processEvents()
            pix = QPixmap(window.size())
            window.render(pix)
            ok.append(module_name)
        except Exception as e:
            fail.append((module_name, '%s: %s' % (type(e).__name__, e)))
            traceback.print_exc()

    print('通过 %d / %d' % (len(ok), len(DEMOS)))
    if fail:
        for name, err in fail:
            print('  -', name, '->', err)
        sys.exit(1)


if __name__ == '__main__':
    main()

