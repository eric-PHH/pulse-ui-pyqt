# coding: utf-8
"""用新图标与 qss 渲染实际控件，输出对照截图（light / dark）。"""
import os
import sys

os.environ.pop('QT_QPA_PLATFORM', None)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PyQt5.QtCore import QSize, Qt, QThread
from PyQt5.QtGui import QColor, QImage, QPainter
from PyQt5.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel,
                             QTreeWidget, QTreeWidgetItem, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget)

from pulseui import (PulseIcon, TableWidget as ui_table, TreeWidget as ui_tree, setTheme, Theme, PrimaryPushButton, PushButton,
                     ToolButton, TransparentToolButton, CheckBox, ComboBox,
                     SpinBox, DoubleSpinBox, SwitchButton, LineEdit, Slider,
                     isDarkTheme,
                     InfoBar, InfoBarPosition, ProgressBar, RadioButton,
                     PrimaryDropDownPushButton, TableView, TreeView,
                     SegmentedWidget, SearchLineEdit, PulseWidget)


def build():
    w = PulseWidget()
    w.setWindowTitle('pulseui icon set')
    w.resize(760, 596)
    body = QWidget()
    out = QVBoxLayout(w)
    out.setContentsMargins(24, 24, 24, 24)
    out.setSpacing(14)

    row = QHBoxLayout()
    row.setSpacing(10)
    b = PrimaryPushButton(PulseIcon.SEND, '发送')
    row.addWidget(b)
    row.addWidget(PushButton(PulseIcon.SAVE, '保存'))
    row.addWidget(PushButton(PulseIcon.DELETE, '删除'))
    row.addWidget(ToolButton(PulseIcon.SETTING))
    row.addWidget(TransparentToolButton(PulseIcon.MORE))
    row.addWidget(TransparentToolButton(PulseIcon.EDIT))
    row.addWidget(PrimaryDropDownPushButton(PulseIcon.DOWNLOAD, '导出'))
    row.addStretch(1)
    out.addLayout(row)

    row = QHBoxLayout()
    row.setSpacing(12)
    cb = CheckBox('启用检测')
    cb.setChecked(True)
    row.addWidget(cb)
    cb2 = CheckBox('三态项')
    cb2.setTristate(True)
    cb2.setCheckState(Qt.PartiallyChecked)
    row.addWidget(cb2)
    rb = RadioButton('单选 A')
    rb.setChecked(True)
    row.addWidget(rb)
    sw = SwitchButton()
    sw.setOnText('开')
    sw.setOffText('关')
    row.addWidget(sw)
    cbo = ComboBox()
    cbo.addItems(['机种 G1612', '机种 G1614'])
    row.addWidget(cbo)
    row.addWidget(SearchLineEdit())
    row.addStretch(1)
    out.addLayout(row)

    row = QHBoxLayout()
    row.setSpacing(12)
    le = LineEdit()
    le.setText('输入内容')
    row.addWidget(le)
    sp = SpinBox()
    sp.setValue(12)
    row.addWidget(sp)
    dsp = DoubleSpinBox()
    dsp.setValue(3.5)
    row.addWidget(dsp)
    sl = Slider(Qt.Horizontal)
    sl.setValue(60)
    row.addWidget(sl, 1)
    pb = ProgressBar()
    pb.setValue(45)
    row.addWidget(pb, 1)
    out.addLayout(row)

    seg = SegmentedWidget()
    seg.addItem('a', '实时曲线', icon=PulseIcon.PIE_SINGLE)
    seg.addItem('b', '热图', icon=PulseIcon.TILES)
    seg.addItem('c', '报表', icon=PulseIcon.DOCUMENT)
    out.addWidget(seg)

    table = ui_table()
    table.setRowCount(3)
    table.setColumnCount(3)
    table.setFixedHeight(150)
    table.setHorizontalHeaderLabels(['时间', '幅值', '判定'])
    for r in range(3):
        for c in range(3):
            table.setItem(r, c, QTableWidgetItem('%d-%d' % (r, c)))
    table.setSortingEnabled(True)
    out.addWidget(table)

    tree = ui_tree()
    tree.setFixedHeight(190)
    tree.setColumnWidth(0, 200)
    tree.setHeaderLabels(['节点', '值'])
    root = QTreeWidgetItem(tree, ['产线 A'])
    QTreeWidgetItem(root, ['工位 1', 'OK'])
    QTreeWidgetItem(root, ['工位 2', 'NG'])
    root.setExpanded(True)
    QTreeWidgetItem(tree, ['产线 B'])
    out.addWidget(tree)

    line = QFrame()
    line.setFrameShape(QFrame.HLine)
    out.addWidget(line)

    for kind, text in ((InfoBar.info, '采集已连接'),
                       (InfoBar.success, '训练完成'),
                       (InfoBar.warning, '弱异音置信度偏低'),
                       (InfoBar.error, '设备无响应')):
        bar = kind('', text, orient=Qt.Horizontal, isClosable=True,
                   position=InfoBarPosition.NONE, duration=-1, parent=w)
        bar.setAttribute(Qt.WA_DontShowOnScreen, True)
        out.addWidget(bar)

    out.addStretch(1)
    
    return w


def grab(w, path):
    w.setAttribute(Qt.WA_DontShowOnScreen, True)
    w.show()
    # 背景色是动画淡入的，等它走完再截图
    for _ in range(40):
        QApplication.processEvents()
        QThread.msleep(15)
    img = QImage(w.size(), QImage.Format_ARGB32)
    # PulseWidget 的底色是交给 Windows 的 Mica 画的，离屏是透明的，
    # 这里自己垫一层主题底色，否则截图会是白底白字
    img.fill(QColor('#1c1c1c') if isDarkTheme() else QColor('#f4f4f4'))
    w.render(img)
    img.save(path)
    print(path)


def main():
    app = QApplication(sys.argv)

    for theme, name in ((Theme.LIGHT, 'light'), (Theme.DARK, 'dark')):
        setTheme(theme)
        w = build()
        grab(w, os.path.join(ROOT, 'tools', 'gallery_%s.png' % name))

    # 逐个渲染 174 个图标，确认没有空图
    setTheme(Theme.LIGHT)
    bad = []
    for icon in PulseIcon:
        for color in ('#000000', '#ffffff'):
            pm = icon.icon(color=color).pixmap(24, 24)
            img = pm.toImage()
            drawn = any(img.pixelColor(x, y).alpha() > 0
                        for x in range(0, 24, 2) for y in range(0, 24, 2))
            if pm.isNull() or not drawn:
                bad.append((icon.value, color))
    print('空图标:', bad or '无')


if __name__ == '__main__':
    main()
