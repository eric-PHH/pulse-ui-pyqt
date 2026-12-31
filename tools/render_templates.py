"""把九份蓝图模板渲染成 ``docs/images/template-*.png``（浅色）与 ``-dark.png``（深色）。

    python tools/render_templates.py [--only dock_shell] [--dark]

模板 spec 来自本仓的 ``docs/templates.json``（`tools/export_templates.py` 生成），
pulse-widgets（PySide6 / MIT）那份是它派生出来的副本，所以同一份文档驱动的两张图可直接对照看平替效果。

断图用本机平台插件跑（不要设 QT_QPA_PLATFORM=offscreen）：offscreen 没有系统中文字体，
中文会变方块。
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

os.environ.pop('QT_QPA_PLATFORM', None)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt5.QtWidgets import QApplication          # noqa: E402

from pulseui import Theme, TrendChart, buildFromBlueprint, setTheme   # noqa: E402

OUT = ROOT / 'docs' / 'images'
TEMPLATES = ROOT / 'docs' / 'templates.json'


def pump(app, milliseconds: int) -> None:
    end = time.time() + milliseconds / 1000.0
    while time.time() < end:
        app.processEvents()
        time.sleep(0.008)


def seedCharts(window) -> None:
    """模板里只写了通道名，截图不该是空网格：给每块趋势灌一屏形状。"""
    for chart in window.findChildren(TrendChart):
        channels = max(1, len(chart.channels()))
        for index in range(48):
            values = [(-32 if k == 0 else -38) + 7 * math.sin(index * 0.4 + 1.1 * k)
                      for k in range(channels)]
            chart.appendMany(*values, timestamp=-11.0 + index * 0.24)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--only', default='', help='只渲染这一份模板')
    parser.add_argument('--dark', action='store_true', help='深色主题')
    args = parser.parse_args(argv)

    doc = json.loads(TEMPLATES.read_text(encoding='utf-8'))
    specs = {item['name']: item['spec'] for item in doc['templates']}

    OUT.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    setTheme(Theme.DARK if args.dark else Theme.LIGHT)
    suffix = '-dark' if args.dark else ''

    for name, spec in specs.items():
        if args.only and name != args.only:
            continue
        data = dict(spec)
        data['theme'] = 'dark' if args.dark else 'light'
        window = buildFromBlueprint(data)
        seedCharts(window)
        width, height = (data.get('size') or [1100, 700])[:2]
        window.show()
        pump(app, 200)
        hint = window.minimumSizeHint()
        window.resize(max(int(width), hint.width()), max(int(height), hint.height()))
        pump(app, 420)
        window.resize(max(int(width), hint.width()), max(int(height), hint.height()))
        pump(app, 160)
        target = OUT / ('template-%s%s.png' % (name, suffix))
        window.grab().save(str(target))
        window.close()
        pump(app, 60)
        print('saved', target.name)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
