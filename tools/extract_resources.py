# coding: utf-8
"""把 pulseui/_rc/resource.py 里编译进去的资源还原成真实文件树（assets/）。

QDirIterator 遍历 :/ 下的每个文件，按原路径写盘。用于重建 qrc 之前拿到
qss、png、i18n 等既有素材（图标会被重新绘制后覆盖）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5.QtCore import QDir, QDirIterator, QFile, QIODevice
from PyQt5.QtWidgets import QApplication

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets')

app = QApplication(sys.argv)
QDir.addSearchPath('res', ':/')

import pulseui._rc.resource  # noqa: E402  注册资源

roots = [':/pulsewidgets_qt5', ':/pulseframelesswindow_qt5']
count = 0

paths = []
for root in roots:
    it = QDirIterator(root, QDir.Files | QDir.NoDotAndDotDot, QDirIterator.Subdirectories)
    while it.hasNext():
        paths.append(it.next())

for path in paths:
    rel = path[len(':/'):]
    dst = os.path.join(OUT, rel.replace('/', os.sep))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    f = QFile(path)
    if not f.open(QIODevice.ReadOnly):
        print('打开失败:', path)
        continue
    data = bytes(f.readAll())
    f.close()
    with open(dst, 'wb') as fp:
        fp.write(data)
    count += 1

print('还原 %d 个资源 -> %s' % (count, OUT))
