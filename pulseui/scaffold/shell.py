# coding: utf-8
"""上位机主窗体骨架。

这里只做两件"壳"的事，业务页面照样自己往里塞：

``HostShell``
    基于 :class:`PulseWindow` 的多页面上位机：左侧导航 + 页头（标题/副标题/信号塔/命令按钮）
    + 页面栈 + 底部状态条。适合"总览 / 工位 / 参数 / 报警"这种分页的产线软件。

``PanelShell``
    单页面板：页头 + 内容区 + 状态条，不带导航和系统标题栏。
    适合一个工位一个窗口的检测台，或者内嵌到别的界面里的子区域。

两者共用 :class:`ShellHeader` 与 :class:`ShellFooter`，属性式 API 都能直接用，
也可以整窗由 :func:`pulseui.buildFromBlueprint` 从一份 JSON 蓝图搭出来。
"""
from PyQt5.QtCore import Qt, QTimer, QTime
from PyQt5.QtGui import QColor, QPainter
from PyQt5.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ..theme.style_sheet import isDarkTheme
from ..window import PulseWindow
from ..widgets.basic.button import PrimaryPushButton, PushButton
from ..widgets.basic.label import BodyLabel, CaptionLabel, SubtitleLabel
from ..widgets.container.card_widget import SimpleCardWidget
from ..widgets.industrial.status_lamp import LampState, StatusLamp

LIGHT_BACKGROUND = '#eef0f3'
DARK_BACKGROUND = '#1c1c1c'


def _state(value):
    """把 ``'run'`` / ``'ok'`` 这类字符串换成 :class:`LampState`。"""
    if isinstance(value, LampState):
        return value
    if isinstance(value, str):
        try:
            return LampState[value.strip().upper()]
        except KeyError:
            raise ValueError('unknown lamp state: %r' % value)
    return value


class ShellHeader(SimpleCardWidget):
    """页头卡片：左边标题 + 副标题，右边状态灯、信号塔和命令按钮。

    Parameters
    ----------
    title, subtitle: str
        主标题与副标题，副标题一般写产线/工位/版本。

    state: str | LampState
        右侧状态灯，默认 ``off``。
    """

    def __init__(self, title: str = '', subtitle: str = '', state=LampState.OFF, parent=None):
        super().__init__(parent)
        self.setBorderRadius(10)

        self.hBoxLayout = QHBoxLayout(self)
        self.hBoxLayout.setContentsMargins(16, 10, 12, 10)
        self.hBoxLayout.setSpacing(10)

        self.titleLabel = SubtitleLabel(title)
        self.subtitleLabel = CaptionLabel(subtitle)

        textLayout = QVBoxLayout()
        textLayout.setSpacing(2)
        textLayout.addWidget(self.titleLabel)
        if subtitle:
            textLayout.addWidget(self.subtitleLabel)
        else:
            self.subtitleLabel.hide()

        self.hBoxLayout.addLayout(textLayout)
        self.hBoxLayout.addStretch(1)

        self.stateLamp = StatusLamp('', _state(state), lampSize=10)
        self.hBoxLayout.addWidget(self.stateLamp)

        self.commandLayout = QHBoxLayout()
        self.commandLayout.setSpacing(8)
        self.hBoxLayout.addLayout(self.commandLayout)

        self._commands = []

    # ------------------------------------------------------------------ 标题
    def setTitle(self, text: str):
        """设置页头主标题。"""
        self.titleLabel.setText(text)

    def title(self) -> str:
        return self.titleLabel.text()

    def setSubtitle(self, text: str):
        """设置页头副标题，空字符串会隐藏它。"""
        self.subtitleLabel.setText(text)
        self.subtitleLabel.setVisible(bool(text))

    def subtitle(self) -> str:
        return self.subtitleLabel.text()

    # ------------------------------------------------------------------ 状态
    def setState(self, state, text: str = None):
        """设置右侧状态灯；``text`` 为空时沿用上一次的文字。"""
        self.stateLamp.setState(_state(state))
        if text is not None:
            self.stateLamp.setText(text)

    def state(self):
        return self.stateLamp.state()

    def setStateText(self, text: str):
        self.stateLamp.setText(text)

    # ------------------------------------------------------------------ 命令
    def addCommand(self, text: str, slot=None, primary: bool = False, icon=None, name: str = ''):
        """在页头右侧加一个命令按钮，返回按钮本身。"""
        button = PrimaryPushButton(text) if primary else PushButton(text)
        if icon is not None:
            button.setIcon(icon)
        if slot is not None:
            button.clicked.connect(slot)
        if name:
            button.setObjectName(name)
        self.commandLayout.addWidget(button)
        self._commands.append(button)
        return button

    def commands(self):
        """页头里所有命令按钮，按添加顺序。"""
        return list(self._commands)

    def clearCommands(self):
        for button in self._commands:
            self.commandLayout.removeWidget(button)
            button.deleteLater()
        self._commands = []


class ShellFooter(QWidget):
    """底部状态条：左边一句话状态，右边版本/时间。"""

    def __init__(self, text: str = '', right: str = '', clock: bool = False, parent=None):
        super().__init__(parent)
        self.hBoxLayout = QHBoxLayout(self)
        self.hBoxLayout.setContentsMargins(6, 0, 8, 0)
        self.hBoxLayout.setSpacing(8)

        self.statusLabel = CaptionLabel(text)
        self.rightLabel = CaptionLabel(right)

        self.hBoxLayout.addWidget(self.statusLabel)
        self.hBoxLayout.addStretch(1)
        self.hBoxLayout.addWidget(self.rightLabel)

        self._timer = None
        self.setClockEnabled(clock)

    def setStatus(self, text: str):
        """设置左侧状态文本。"""
        self.statusLabel.setText(text)

    def status(self) -> str:
        return self.statusLabel.text()

    def setRightText(self, text: str):
        self.rightLabel.setText(text)

    def setClockEnabled(self, on: bool):
        """打开后右侧固定显示 ``HH:MM:SS``。"""
        if on and self._timer is None:
            self._timer = QTimer(self)
            self._timer.setInterval(1000)
            self._timer.timeout.connect(self._tick)
            self._timer.start()
            self._tick()
        elif not on and self._timer is not None:
            self._timer.stop()
            self._timer = None

    def _tick(self):
        self.rightLabel.setText(QTime.currentTime().toString('HH:mm:ss'))


class _ShellMixin:
    """两个壳共用的小东西：控件登记表 + 状态/时钟转发。"""

    def _initShellParts(self, title: str, subtitle: str, state, footer: dict):
        self.registry = {}
        self.header = ShellHeader(title, subtitle, state)
        footer = dict(footer or {})
        self.footer = ShellFooter(footer.get('left', ''),
                                 footer.get('right', ''),
                                 clock=bool(footer.get('clock', False)))

    def register(self, name: str, widget: QWidget):
        """按名字登记控件，蓝图构建与 ``widget()`` 都用它。"""
        if name:
            widget.setObjectName(name)
            self.registry[name] = widget
        return widget

    def widget(self, name: str):
        """按名字取控件；先查登记表，再退回 ``findChild``。"""
        if name in self.registry:
            return self.registry[name]
        found = self.findChild(QWidget, name)
        if found is not None:
            self.registry[name] = found
        return found

    def widgets(self) -> dict:
        return dict(self.registry)

    def addCommand(self, text: str, slot=None, primary: bool = False, icon=None, name: str = ''):
        return self.header.addCommand(text, slot, primary, icon, name)

    def commands(self):
        return self.header.commands()

    def setSubtitle(self, text: str):
        self.header.setSubtitle(text)

    def setState(self, state, text: str = None):
        self.header.setState(state, text)

    def setStatus(self, text: str):
        """底部状态条左侧文本。"""
        self.footer.setStatus(text)

    def status(self) -> str:
        return self.footer.status()

    def setFooterRight(self, text: str):
        self.footer.setRightText(text)

    # -- 主题 -------------------------------------------------------------
    def applyNativeTheme(self) -> None:
        """让没有 QSS 的原生容器也跟着主题走。

        ``QMainWindow`` 的空白区、``QDockWidget`` 的面板底、``QTabWidget`` 的标签栏
        都不在样式表覆盖范围内，深色主题下会留一片惨白，所以这里改窗口自己的
        调色板补上。
        """
        from PyQt5.QtGui import QPalette

        dark = isDarkTheme()
        palette = self.palette()
        palette.setColor(QPalette.Window,
                         QColor(DARK_BACKGROUND if dark else LIGHT_BACKGROUND))
        palette.setColor(QPalette.WindowText,
                         QColor('#ededed' if dark else '#1c1c1c'))
        self.setPalette(palette)
        self.setAutoFillBackground(True)
        self.update()


class HostShell(_ShellMixin, PulseWindow):
    """多页面上位机主窗体：导航 + 页头 + 页面栈 + 状态条。

    Parameters
    ----------
    title, subtitle: str
        窗口标题与页头副标题。
    mica: bool
        是否启用 Win11 云母背景。上位机一般要固定底色，默认关闭。

    Examples
    --------------
    >>> host = HostShell('声学检测', '线体 A')
    >>> host.addCommand('开始采集', primary=True)
    >>> page = host.addPage('overview', QWidget(), '总览', 'HOME')
    """

    def __init__(self, title: str = '', subtitle: str = '', parent=None, mica: bool = False,
                 footer: dict = None, state=LampState.OFF):
        super().__init__(parent)
        self._initShellParts(title, subtitle, state, footer)

        self.setWindowTitle(title)
        self.setMicaEffectEnabled(mica)
        self.setCustomBackgroundColor(QColor(LIGHT_BACKGROUND), QColor(DARK_BACKGROUND))

        # PulseWindow 把页面栈放在 widgetLayout 里，这里改成"页头 + 页面栈 + 状态条"一列
        self.widgetLayout.removeWidget(self.stackedWidget)
        self.pageColumn = QVBoxLayout()
        self.pageColumn.setContentsMargins(12, 8, 12, 8)
        self.pageColumn.setSpacing(10)
        self.pageColumn.addWidget(self.header)
        self.pageColumn.addWidget(self.stackedWidget, 1)
        self.pageColumn.addWidget(self.footer)
        self.widgetLayout.addLayout(self.pageColumn, 1)

        self._routes = {}

    # ------------------------------------------------------------------ 页面
    def addPage(self, route: str, widget: QWidget, title: str = '', icon: str = 'HOME',
                position=None, transparent: bool = False):
        """挂一页到导航栏，返回导航项。

        ``route`` 就是页面路由名，也是控件 objectName，之后用 ``goto(route)`` 切页。
        """
        from ..icons.icon import PulseIcon
        from ..widgets.nav.navigation_panel import NavigationItemPosition

        icon = getattr(PulseIcon, icon, PulseIcon.HOME) if isinstance(icon, str) else icon
        position = NavigationItemPosition.TOP if position is None else position
        widget.setObjectName(route)
        item = self.addSubInterface(widget, icon, title or route,
                                    position=position, isTransparent=transparent)
        self._routes[route] = widget
        self.register(route, widget)
        return item

    def goto(self, route: str):
        """切到某一页。"""
        if route not in self._routes:
            raise KeyError('unknown page: %r' % route)
        self.switchTo(self._routes[route])

    def pages(self) -> list:
        return list(self._routes)

    # ------------------------------------------------------------------ 收尾
    def resizeEvent(self, e):
        super().resizeEvent(e)


class PanelShell(_ShellMixin, QWidget):
    """单页面板：页头 + 内容区 + 状态条，没有导航和系统标题栏。

    用作独立窗口时自己设 ``setWindowTitle`` 并 ``resize``；
    也可以作为一个普通控件嵌进别的界面（比如 HostShell 的某一页）。
    """

    def __init__(self, title: str = '', subtitle: str = '', parent=None,
                 footer: dict = None, state=LampState.OFF, margins: int = 0):
        super().__init__(parent)
        self._initShellParts(title, subtitle, state, footer)

        self.vBoxLayout = QVBoxLayout(self)
        self.vBoxLayout.setContentsMargins(margins, margins, margins, margins)
        self.vBoxLayout.setSpacing(10)
        self.vBoxLayout.addWidget(self.header)

        self.bodyLayout = QVBoxLayout()
        self.bodyLayout.setContentsMargins(0, 0, 0, 0)
        self.bodyLayout.setSpacing(8)
        self.vBoxLayout.addLayout(self.bodyLayout, 1)

        self.vBoxLayout.addWidget(self.footer)

        self._body = None

    def setBody(self, widget: QWidget):
        """设置内容区唯一的控件（通常是卡片网格的容器）。"""
        if self._body is not None:
            self.bodyLayout.removeWidget(self._body)
            self._body.deleteLater()
        self._body = widget
        self.bodyLayout.addWidget(widget, 1)
        return widget

    def body(self):
        return self._body

    def addRow(self, layout):
        """往内容区追加一行布局，想自己拼页面时用。"""
        self.bodyLayout.addLayout(layout)
        return layout

    def paintEvent(self, e):
        painter = QPainter(self)
        painter.fillRect(self.rect(),
                         QColor(DARK_BACKGROUND) if isDarkTheme() else QColor(LIGHT_BACKGROUND))
