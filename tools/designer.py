# coding: utf-8
"""Pulse Designer：可视化摆界面 —— 拖控件、改属性、存蓝图、导 Python。

三块内容：

- 左边**控件库**：pulseui 里能进蓝图的 32 个控件，双击就往画布上放一个；
- 中间**画布**：拖动移动、右下角拖动改尺寸、Delete 删除、方向键微调（8 px，按住 Ctrl 是 1 px）；
- 右边**属性表**：name / x / y / 宽 / 高，以及控件自己的属性（text / value / state / unit ...）。

存下来的是 standard blueprint JSON（``layout.type = 'absolute'``），
所以同一个文件既能 ``buildFromBlueprint`` 直接跑，也能 ``exportBlueprintPython`` 导成静态代码。

    python tools/designer.py
    python tools/designer.py --open x.blueprint.json
"""
import argparse
import json
import os
import sys

os.environ.pop('QT_QPA_PLATFORM', None)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'examples'))

from PyQt5.QtCore import QPoint, QRect, Qt
from PyQt5.QtGui import QColor, QFont, QPainter, QPen
from PyQt5.QtWidgets import (QApplication, QComboBox, QFileDialog, QHBoxLayout, QLineEdit,
                             QListWidget, QListWidgetItem, QMainWindow, QSplitter,
                             QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from pulseui import (BLUEPRINT_WIDGETS, CaptionLabel, ComboBox, PrimaryPushButton, PushButton,
                     SimpleCardWidget, StrongBodyLabel, buildFromBlueprint,
                     exportBlueprintPython, isDarkTheme)
from pulseui.scaffold import makeWidget

#: 控件库里的分组，只影响浏览顺序。
GROUPS = [
    ('文本', ['CaptionLabel', 'BodyLabel', 'StrongBodyLabel', 'SubtitleLabel', 'TitleLabel',
              'LargeTitleLabel']),
    ('按钮与输入', ['PushButton', 'PrimaryPushButton', 'TransparentPushButton', 'ToolButton',
                    'LineEdit', 'SearchLineEdit', 'ComboBox', 'Slider', 'TableWidget']),
    ('工业件', ['StatusLamp', 'SignalTower', 'DialGauge', 'TankGauge', 'BarMeter', 'TrendChart',
                'LevelMeter', 'SpectrumBars', 'VerdictPanel', 'CycleTimer', 'AlarmBar',
                'CTHistogram']),
    ('Pulse', ['PulseRing', 'PulseBeacon', 'PulseTrain', 'PulseMark', 'WaveScope']),
    ('容器', ['SimpleCardWidget', 'HeaderCardWidget']),
]

#: 属性表里始终出现的几何键。
GEOMETRY_KEYS = ('name', 'x', 'y', 'width', 'height')
#: 数值型属性的解析方式。
NUMERIC = ('x', 'y', 'width', 'height', 'minimum', 'maximum', 'value', 'channels', 'timeBase')
#: 只影响摆放、不写进控件属性的键（widget 要留着认类名）。
SKIP_KEYS = ('x', 'y', 'width', 'height')


class Canvas(QWidget):
    """自由摆放的画布：控件真身就躺在上面，鼠标事件由画布统一处理。"""

    GRID = 8
    HANDLE = 14

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(960, 620)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)
        self.entries = []
        self.widgets = []
        self.selected = -1
        self.onSelect = None
        self._mode = None
        self._press = QPoint()
        self._origin = None

    # ------------------------------------------------------------------ 增删
    def addWidgetOf(self, clsName: str):
        cls = BLUEPRINT_WIDGETS[clsName]
        probe = cls()
        hint = probe.sizeHint()
        probe.deleteLater()
        width = max(120, min(520, max(hint.width(), 160)))
        height = max(48, min(360, max(hint.height(), 60)))
        count = len(self.entries)
        entry = {
            'widget': clsName,
            'name': '',
            'x': 24 + (count % 5) * 28,
            'y': 24 + (count % 4) * 28,
            'width': width,
            'height': height,
        }
        self.entries.append(entry)
        self._spawn(len(self.entries) - 1)
        self.select(len(self.entries) - 1)
        return entry

    def removeSelected(self):
        if self.selected < 0:
            return
        index = self.selected
        self.widgets[index].setParent(None)
        self.widgets[index].deleteLater()
        del self.widgets[index]
        del self.entries[index]
        self.selected = min(index, len(self.entries) - 1)
        self.select(self.selected)
        self.update()

    def clear(self):
        for widget in self.widgets:
            widget.setParent(None)
            widget.deleteLater()
        self.entries = []
        self.widgets = []
        self.selected = -1
        self.select(-1)
        self.update()

    def load(self, entries):
        self.clear()
        for entry in entries:
            self.entries.append(dict(entry))
        for i in range(len(self.entries)):
            self._spawn(i)
        self.update()

    def entry(self, index: int):
        return self.entries[index] if 0 <= index < len(self.entries) else None

    # ------------------------------------------------------------------ 内部
    def _props(self, entry: dict):
        return {k: v for k, v in entry.items() if k not in SKIP_KEYS}

    def _spawn(self, index: int):
        entry = self.entries[index]
        widget = makeWidget(self._props(entry))
        widget.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        widget.setParent(self)
        widget.setGeometry(entry['x'], entry['y'], entry['width'], entry['height'])
        widget.show()
        self.widgets.insert(index, widget)

    def refresh(self, index: int):
        """属性改完重建那一个控件（几何也一起摆正）。"""
        if not 0 <= index < len(self.entries):
            return
        self.widgets[index].setParent(None)
        self.widgets[index].deleteLater()
        del self.widgets[index]
        entry = self.entries[index]
        widget = makeWidget(self._props(entry))
        widget.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        widget.setParent(self)
        widget.setGeometry(entry['x'], entry['y'], entry['width'], entry['height'])
        widget.show()
        self.widgets.insert(index, widget)
        self.update()

    def select(self, index: int):
        self.selected = index
        if self.onSelect is not None:
            self.onSelect(index)
        self.update()

    def _hit(self, pos: QPoint):
        for i in range(len(self.entries) - 1, -1, -1):
            entry = self.entries[i]
            rect = QRect(entry['x'], entry['y'], entry['width'], entry['height'])
            if rect.contains(pos):
                return i
        return None

    # ------------------------------------------------------------------ 事件
    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        self.setFocus()
        index = self._hit(event.pos())
        if index is None:
            self.select(-1)
            return
        self.select(index)
        entry = self.entries[index]
        corner = QPoint(entry['x'] + entry['width'], entry['y'] + entry['height'])
        near = abs(event.pos().x() - corner.x()) <= self.HANDLE and \
            abs(event.pos().y() - corner.y()) <= self.HANDLE
        self._mode = 'resize' if near else 'move'
        self._press = event.pos()
        self._origin = dict(entry)

    def mouseMoveEvent(self, event):
        if self._mode is None:
            index = self._hit(event.pos())
            hot = False
            if index is not None:
                entry = self.entries[index]
                corner = QPoint(entry['x'] + entry['width'], entry['y'] + entry['height'])
                hot = abs(event.pos().x() - corner.x()) <= self.HANDLE and \
                    abs(event.pos().y() - corner.y()) <= self.HANDLE
            self.setCursor(Qt.SizeFDiagCursor if hot else Qt.ArrowCursor)
            return

        entry = self.entries[self.selected]
        delta = event.pos() - self._press
        if self._mode == 'move':
            x = _snap(self._origin['x'] + delta.x(), self.GRID)
            y = _snap(self._origin['y'] + delta.y(), self.GRID)
            entry['x'] = max(0, min(self.width() - 20, x))
            entry['y'] = max(0, min(self.height() - 20, y))
            self.widgets[self.selected].move(entry['x'], entry['y'])
        else:
            width = max(40, _snap(self._origin['width'] + delta.x(), self.GRID))
            height = max(28, _snap(self._origin['height'] + delta.y(), self.GRID))
            entry['width'] = width
            entry['height'] = height
            self.widgets[self.selected].resize(width, height)
        if self.onSelect is not None:
            self.onSelect(self.selected)
        self.update()

    def mouseReleaseEvent(self, event):
        self._mode = None

    def keyPressEvent(self, event):
        if self.selected < 0:
            return
        entry = self.entries[self.selected]
        step = 1 if event.modifiers() & Qt.ControlModifier else 8
        key = event.key()
        if key == Qt.Key_Delete:
            self.removeSelected()
            return
        if key in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down):
            if key == Qt.Key_Left:
                entry['x'] = max(0, entry['x'] - step)
            elif key == Qt.Key_Right:
                entry['x'] = entry['x'] + step
            elif key == Qt.Key_Up:
                entry['y'] = max(0, entry['y'] - step)
            else:
                entry['y'] = entry['y'] + step
            self.widgets[self.selected].move(entry['x'], entry['y'])
            if self.onSelect is not None:
                self.onSelect(self.selected)
            self.update()
            return
        super().keyPressEvent(event)

    # ------------------------------------------------------------------ 绘制
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor('#1c1c1c') if isDarkTheme() else QColor('#f4f4f4'))

        pen = QPen(QColor(255, 255, 255, 24) if isDarkTheme() else QColor(0, 0, 0, 20))
        pen.setWidth(1)
        painter.setPen(pen)
        for x in range(0, self.width(), self.GRID * 4):
            painter.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), self.GRID * 4):
            painter.drawLine(0, y, self.width(), y)

        if self.selected < 0:
            return
        entry = self.entries[self.selected]
        rect = QRect(entry['x'], entry['y'], entry['width'], entry['height'])
        pen = QPen(QColor('#009FAA') if not isDarkTheme() else QColor('#29F1FF'))
        pen.setWidth(1)
        pen.setStyle(Qt.DashLine)
        painter.setPen(pen)
        painter.drawRect(rect.adjusted(0, 0, -1, -1))

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor('#009FAA') if not isDarkTheme() else QColor('#29F1FF'))
        painter.drawRect(rect.right() - 6, rect.bottom() - 6, 7, 7)

        painter.setPen(QColor('#0b6b73') if not isDarkTheme() else QColor('#9fe9ff'))
        painter.setFont(QFont('Segoe UI', 8))
        painter.drawText(rect.x(), rect.bottom() + 14,
                         '%s  %dx%d' % (entry['widget'], entry['width'], entry['height']))
        painter.setPen(QColor('#8a8a8a'))
        painter.drawText(rect.right() - 46, rect.top() - 6, '%d, %d' % (entry['x'], entry['y']))


def _snap(value: int, grid: int) -> int:
    return int(round(value / float(grid))) * grid


class Designer(QMainWindow):
    """设计器主窗口。"""

    def __init__(self, path: str = ''):
        super().__init__()
        self.setWindowTitle('Pulse Designer · 蓝图编辑')
        self.resize(1340, 880)
        self._filling = False
        self._preview = None

        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(10, 10, 10, 8)
        outer.setSpacing(8)

        outer.addWidget(self._buildToolbar())
        outer.addWidget(self._buildSplitter(), 1)
        self.statusLabel = CaptionLabel('双击左侧控件就往画布上放一个；拖动改位置，右下角拖动改尺寸')
        outer.addWidget(self.statusLabel)

        self._refreshLibrary()
        if path:
            self._loadPath(path)

    # ------------------------------------------------------------------ 布局
    def _buildToolbar(self):
        bar = SimpleCardWidget()
        bar.setBorderRadius(10)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 8, 14, 8)
        layout.setSpacing(8)

        layout.addWidget(StrongBodyLabel('Pulse Designer'))
        layout.addWidget(CaptionLabel('蓝图 = 控件 + 位置 + 属性'))
        layout.addStretch(1)

        self.shellBox = ComboBox()
        self.shellBox.addItems(['host', 'panel', 'menu', 'toolbar', 'dock', 'studio', 'tray'])
        self.shellBox.setFixedWidth(96)
        layout.addWidget(CaptionLabel('壳'))
        layout.addWidget(self.shellBox)

        self.sizeEdit = QLineEdit('1240x820')
        self.sizeEdit.setFixedWidth(110)
        layout.addWidget(CaptionLabel('尺寸'))
        layout.addWidget(self.sizeEdit)

        for text, slot, primary in (
            ('新建', self._new, False),
            ('打开', self._open, False),
            ('保存', self._save, False),
            ('导出 Python', self._export, True),
            ('预览', self._previewRun, False),
            ('删除', lambda: self.canvas.removeSelected(), False),
        ):
            button = PrimaryPushButton(text) if primary else PushButton(text)
            button.clicked.connect(slot)
            layout.addWidget(button)
        return bar

    def _buildSplitter(self):
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(8)

        # 左：控件库
        libraryCard = SimpleCardWidget()
        libraryCard.setBorderRadius(10)
        libraryLayout = QVBoxLayout(libraryCard)
        libraryLayout.setContentsMargins(10, 10, 10, 10)
        libraryLayout.setSpacing(6)
        libraryLayout.addWidget(StrongBodyLabel('控件库'))
        libraryLayout.addWidget(CaptionLabel('双击添加'))
        self.library = QListWidget()
        self.library.itemDoubleClicked.connect(self._addFromLibrary)
        libraryLayout.addWidget(self.library, 1)
        libraryCard.setMinimumWidth(230)

        # 中：画布
        canvasCard = SimpleCardWidget()
        canvasCard.setBorderRadius(10)
        canvasLayout = QVBoxLayout(canvasCard)
        canvasLayout.setContentsMargins(0, 0, 0, 0)
        self.canvas = Canvas()
        self.canvas.onSelect = self._onSelect
        canvasLayout.addWidget(self.canvas)

        # 右：属性
        propCard = SimpleCardWidget()
        propCard.setBorderRadius(10)
        propLayout = QVBoxLayout(propCard)
        propLayout.setContentsMargins(10, 10, 10, 10)
        propLayout.setSpacing(6)
        propLayout.addWidget(StrongBodyLabel('属性'))
        self.props = QTableWidget(0, 2)
        self.props.setHorizontalHeaderLabels(['键', '值'])
        self.props.horizontalHeader().setStretchLastSection(True)
        self.props.verticalHeader().setVisible(False)
        self.props.itemChanged.connect(self._onPropEdited)
        propLayout.addWidget(self.props, 1)

        extraRow = QHBoxLayout()
        extraRow.setSpacing(6)
        self.extraKey = QLineEdit()
        self.extraKey.setPlaceholderText('键，如 text')
        self.extraValue = QLineEdit()
        self.extraValue.setPlaceholderText('值')
        addButton = PushButton('＋')
        addButton.setFixedWidth(36)
        addButton.clicked.connect(self._addExtraProp)
        extraRow.addWidget(self.extraKey)
        extraRow.addWidget(self.extraValue)
        extraRow.addWidget(addButton)
        propLayout.addLayout(extraRow)
        propCard.setMinimumWidth(250)

        splitter.addWidget(libraryCard)
        splitter.addWidget(canvasCard)
        splitter.addWidget(propCard)
        splitter.setSizes([240, 800, 260])
        return splitter

    def _refreshLibrary(self):
        self.library.clear()
        for group, names in GROUPS:
            head = QListWidgetItem('— %s —' % group)
            head.setFlags(Qt.NoItemFlags)
            self.library.addItem(head)
            for name in names:
                if name not in BLUEPRINT_WIDGETS:
                    continue
                item = QListWidgetItem(name)
                item.setData(Qt.UserRole, name)
                self.library.addItem(item)

    # ------------------------------------------------------------------ 交互
    def _addFromLibrary(self, item):
        name = item.data(Qt.UserRole)
        if name:
            self.canvas.addWidgetOf(name)
            self.statusLabel.setText('已添加 %s，拖动摆位置' % name)

    def _addExtraProp(self):
        if self.canvas.selected < 0:
            return
        key = self.extraKey.text().strip()
        if not key:
            return
        value = self.extraValue.text()
        entry = self.canvas.entry(self.canvas.selected)
        entry[key] = _parseValue(key, value)
        self.extraKey.clear()
        self.extraValue.clear()
        self.canvas.refresh(self.canvas.selected)
        self._fillProps(self.canvas.selected)

    def _onSelect(self, index: int):
        self._fillProps(index)

    def _fillProps(self, index: int):
        self._filling = True
        self.props.setRowCount(0)
        entry = self.canvas.entry(index)
        if entry is None:
            self._filling = False
            self.statusLabel.setText('未选中控件')
            return
        rows = ['widget'] + list(GEOMETRY_KEYS)
        for key in entry:
            if key in GEOMETRY_KEYS or key == 'widget':
                continue
            rows.append(key)
        self.props.setRowCount(len(rows))
        for row, key in enumerate(rows):
            keyItem = QTableWidgetItem(key)
            keyItem.setFlags(Qt.ItemIsEnabled)
            self.props.setItem(row, 0, keyItem)
            value = entry.get('widget') if key == 'widget' else entry.get(key, '')
            valueItem = QTableWidgetItem(str(value))
            if key == 'widget':
                valueItem.setFlags(Qt.ItemIsEnabled)
            self.props.setItem(row, 1, valueItem)
        self._filling = False
        self.statusLabel.setText('选中 %s · %s' % (entry['widget'], entry.get('name') or '未命名'))

    def _onPropEdited(self, item):
        if self._filling or self.canvas.selected < 0 or item.column() != 1:
            return
        entry = self.canvas.entry(self.canvas.selected)
        key = self.props.item(item.row(), 0).text()
        if key == 'widget':
            return
        if key not in entry and key not in GEOMETRY_KEYS:
            return
        entry[key] = _parseValue(key, item.text())
        self.canvas.refresh(self.canvas.selected)
        self._fillProps(self.canvas.selected)

    # ------------------------------------------------------------------ 蓝图
    def _windowSize(self):
        text = self.sizeEdit.text().strip().lower().replace('*', 'x')
        try:
            width, height = text.split('x')
            return int(width), int(height)
        except ValueError:
            return 1240, 820

    def currentSpec(self) -> dict:
        width, height = self._windowSize()
        items = []
        for entry in self.canvas.entries:
            item = dict(entry)
            items.append(item)
        return {
            'version': 1,
            'shell': self.shellBox.currentText(),
            'title': 'Pulse 上位机',
            'subtitle': '由 Designer 摆出来的界面',
            'size': [width, height],
            'footer': {'left': '就绪', 'clock': True},
            'layout': {'type': 'absolute', 'width': width - 24, 'height': height - 160,
                       'items': items},
        }

    def _new(self):
        self.canvas.clear()
        self.props.setRowCount(0)
        self.statusLabel.setText('已新建空白画布')

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(self, '打开蓝图', ROOT, '蓝图 (*.json)')
        if path:
            self._loadPath(path)

    def _loadPath(self, path: str):
        try:
            with open(path, 'r', encoding='utf-8') as handle:
                spec = json.load(handle)
        except (OSError, ValueError) as error:
            self.statusLabel.setText('打不开：%s' % error)
            return
        layout = spec.get('layout') or {}
        if layout.get('type') != 'absolute':
            self.statusLabel.setText('这份蓝图是 %s 布局，Designer 只编辑 absolute 布局'
                                     % (layout.get('type') or '未知'))
            return
        self.shellBox.setCurrentText(spec.get('shell', 'host'))
        size = spec.get('size') or [1240, 820]
        self.sizeEdit.setText('%dx%d' % (int(size[0]), int(size[1])))
        self.canvas.load(layout.get('items', []))
        self.statusLabel.setText('已打开 %s（%d 个控件）'
                                 % (os.path.basename(path), len(self.canvas.entries)))

    def _save(self):
        path, _ = QFileDialog.getSaveFileName(self, '保存蓝图', os.path.join(ROOT, 'ui.json'),
                                             '蓝图 (*.json)')
        if not path:
            return
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump(self.currentSpec(), handle, ensure_ascii=False, indent=2)
        self.statusLabel.setText('已保存 %s' % os.path.basename(path))

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(self, '导出 Python',
                                              os.path.join(ROOT, 'ui_generated.py'),
                                             'Python (*.py)')
        if not path:
            return
        source = exportBlueprintPython(self.currentSpec())
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(source)
        self.statusLabel.setText('已导出 %s' % os.path.basename(path))

    def _previewRun(self):
        spec = self.currentSpec()
        if self._preview is not None:
            self._preview.close()
        self._preview = buildFromBlueprint(spec)
        self._preview.show()
        self.statusLabel.setText('预览已打开（%d 个控件）' % len(self.canvas.entries))


def _parseValue(key: str, text: str):
    """属性表里的字符串还原成蓝图值。"""
    text = text.strip()
    if key in NUMERIC:
        try:
            number = float(text)
            return int(number) if number.is_integer() else number
        except ValueError:
            return text
    return text


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--open', default='', help='打开一份蓝图 json')
    parser.add_argument('--shot', default='', help='渲染一张界面截图后退出')
    args = parser.parse_args()

    app = QApplication(sys.argv)
    window = Designer(args.open)
    if args.shot:
        from demo_kit import grab

        canvas = window.canvas
        canvas.addWidgetOf('WaveScope')
        canvas.addWidgetOf('BarMeter')
        canvas.addWidgetOf('PulseRing')
        canvas.addWidgetOf('StatusLamp')
        plans = [
            {'x': 24, 'y': 24, 'width': 560, 'height': 240},
            {'x': 610, 'y': 60, 'width': 420, 'height': 64,
             'text': '主轴负载', 'maximum': 100, 'unit': '%', 'value': 62},
            {'x': 24, 'y': 300, 'width': 180, 'height': 180,
             'value': 97, 'unit': '%', 'text': '合格'},
            {'x': 240, 'y': 340, 'width': 180, 'height': 60,
             'text': '主轴', 'state': 'run', 'lampSize': 12},
        ]
        for index, plan in enumerate(plans):
            canvas.entries[index].update(plan)
            canvas.refresh(index)
        canvas.select(0)
        print(grab(window, args.shot, ticks=2))
        return
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()

