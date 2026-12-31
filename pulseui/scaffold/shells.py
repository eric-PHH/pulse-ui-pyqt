# coding: utf-8
"""五种"再往上一步"的主窗体结构，和 :mod:`shell` 里的两个壳共用页头页脚。

==========  ==========================================================
MenuShell   菜单栏 + 页面栈：文件 / 编辑 / 视图 这类传统上位机
ToolBarShell 工具栏 + 页面栈：图标动作一排，右端还能塞下拉框/搜索框
DockShell   中央标签页 + 四向可停靠面板：VS / Qt Creator 那种工作台
StudioShell 工具箱 + 画布 + 右侧面板列：PS 那种编辑器布局
TrayShell   托盘常驻 + 主窗显示/隐藏 + 设置：tray_base 那种小工具
==========  ==========================================================

五个壳都接受同一套 ``addCommand`` / ``setState`` / ``setStatus`` / ``register`` /
``widget`` 参数，也都能由蓝图 ``buildFromBlueprint`` 直接搭出来。
"""
from PyQt5.QtCore import QRect, QSize, Qt
from PyQt5.QtGui import QColor, QIcon, QPainter, QPixmap
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import (QAction, QDockWidget, QHBoxLayout, QLabel, QMainWindow, QMenu,
                             QSizePolicy, QSplitter, QStackedWidget, QSystemTrayIcon,
                             QTabWidget, QToolButton, QToolBar, QVBoxLayout, QWidget)

from ..icons.icon import PulseIcon, PulseIconBase, toQIcon
from ..theme.style_sheet import isDarkTheme
from ..widgets.basic.button import TransparentToolButton
from ..widgets.basic.label import StrongBodyLabel
from ..widgets.container.card_widget import SimpleCardWidget
from ..widgets.industrial.status_lamp import LampState
from .shell import DARK_BACKGROUND, LIGHT_BACKGROUND, _ShellMixin

_DOCK_AREAS = {
    'left': Qt.LeftDockWidgetArea,
    'right': Qt.RightDockWidgetArea,
    'bottom': Qt.BottomDockWidgetArea,
    'top': Qt.TopDockWidgetArea,
}


class ShellSurface(QWidget):
    """刷主题底色的普通容器：QMainWindow 的中央区用它，不跟系统壁纸走。"""

    def paintEvent(self, e):
        painter = QPainter(self)
        painter.fillRect(self.rect(),
                         QColor(DARK_BACKGROUND) if isDarkTheme() else QColor(LIGHT_BACKGROUND))


class MenuShell(_ShellMixin, QMainWindow):
    """带菜单栏的主窗体：菜单 + 页头 + 页面栈 + 状态条。

    Parameters
    ----------
    title, subtitle:
        窗口标题与页头副标题。

    Examples
    --------
    >>> shell = MenuShell('声学检测', '线体 A')
    >>> file_menu = shell.addMenu('文件')
    >>> shell.addMenuAction(file_menu, '新建工单', on_new, 'Ctrl+N')
    >>> shell.addPage('overview', page, '总览')
    """

    def __init__(self, title: str = '', subtitle: str = '', parent=None,
                 footer: dict = None, state=LampState.OFF):
        super().__init__(parent)
        self._initShellParts(title, subtitle, state, footer)
        self.setWindowTitle(title)

        surface = ShellSurface()
        column = QVBoxLayout(surface)
        column.setContentsMargins(12, 8, 12, 8)
        column.setSpacing(10)
        column.addWidget(self.header)

        self.stack = QStackedWidget(surface)
        self.stackedWidget = self.stack
        column.addWidget(self.stack, 1)
        column.addWidget(self.footer)
        self.setCentralWidget(surface)

        self._routes = {}
        self._menus = {}
        self.applyNativeTheme()
        self.applyMenuTheme()
        self.menuBar().setNativeMenuBar(False)
        from ..core.config import qconfig
        qconfig.themeChangedFinished.connect(self.applyNativeTheme)
        qconfig.themeChangedFinished.connect(self.applyMenuTheme)

    # -- 主题 -------------------------------------------------------------
    def applyMenuTheme(self) -> None:
        """菜单栏与下拉菜单按主题上色：原生菜单栏不吃 QSS，深色下会顶一条白边。"""
        from ..theme.style_sheet import themeColor

        dark = isDarkTheme()
        surface = '#232323' if dark else '#ffffff'
        window = '#1c1c1c' if dark else '#eef0f3'
        text = '#e6e6e6' if dark else '#24292f'
        hover = 'rgba(255,255,255,0.10)' if dark else 'rgba(0,0,0,0.07)'
        accent = themeColor().name()
        self.menuBar().setStyleSheet(
            'QMenuBar{background:%s;color:%s;border:none;}'
            'QMenuBar::item{background:transparent;color:%s;padding:5px 12px;}'
            'QMenuBar::item:selected{background:%s;color:%s;}'
            'QMenu{background:%s;color:%s;border:1px solid %s;padding:4px;}'
            'QMenu::item{background:transparent;padding:5px 22px 5px 16px;}'
            'QMenu::item:selected{background:%s;color:%s;}'
            'QMenu::separator{height:1px;background:%s;margin:4px 8px;}'
            % (window, text, text, hover, accent, surface, text,
               '#3a3a3a' if dark else '#e2e5ea', hover, accent,
               '#3a3a3a' if dark else '#e2e5ea'))

    def addMenu(self, title: str) -> QMenu:
        """在菜单栏加一级菜单，返回 ``QMenu``。"""
        menu = self.menuBar().addMenu(title)
        self._menus[title] = menu
        return menu

    def menu(self, title: str):
        return self._menus.get(title)

    def menus(self) -> dict:
        return dict(self._menus)

    def addMenuAction(self, menu, text: str, slot=None, shortcut: str = '',
                      checkable: bool = False, separator: bool = False, name: str = ''):
        """往菜单里加一条动作，返回 ``QAction``；``separator=True`` 先插一条分隔线。"""
        if isinstance(menu, str):
            menu = self._menus[menu]
        if separator:
            menu.addSeparator()
        if text == '-':
            menu.addSeparator()
            return None
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(shortcut)
        action.setCheckable(bool(checkable))
        if slot is not None:
            action.triggered.connect(slot)
        if name:
            action.setObjectName(name)
        menu.addAction(action)
        return action

    # -- 页面 -------------------------------------------------------------
    def addPage(self, route: str, widget: QWidget, title: str = '', icon=None,
                position=None, transparent: bool = False):
        """挂一页；菜单里的动作自己调 ``goto(route)`` 切页。"""
        widget.setObjectName(route)
        self.stack.addWidget(widget)
        self._routes[route] = widget
        self.register(route, widget)
        return widget

    def goto(self, route: str) -> None:
        if route not in self._routes:
            raise KeyError('unknown page: %r' % route)
        self.stack.setCurrentWidget(self._routes[route])

    def pages(self) -> list:
        return list(self._routes)


class _ToolSeparator(QWidget):
    """工具栏里的竖分隔线，自绘一条细线。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(9)

    def paintEvent(self, e):  # noqa: N802
        painter = QPainter(self)
        painter.setPen(QColor('#3a3a3a') if isDarkTheme() else QColor('#d8dce2'))
        x = self.width() // 2
        painter.drawLine(x, 4, x, self.height() - 4)


class ToolBarActionButton(QToolButton):
    """工具栏按钮：图标和底板全自绘，不跟系统按钮样式走。

    ``checked`` 时底板铺主色 15%，hover 时铺一层淡灰，图标始终是 Pulse 的单色图标。
    """

    def __init__(self, icon, parent=None, buttonSize: int = 32, iconSize: int = 18):
        super().__init__(parent)
        self._iconSource = icon              # 留着原始图标，渲染时按 SVG 直读
        self._qicon = toQIcon(icon)
        self._pixCache = {}
        self._iconSize = int(iconSize)
        self.setFixedSize(int(buttonSize) + 6, int(buttonSize))
        self.setCursor(Qt.PointingHandCursor)
        self.setIconSize(QSize(self._iconSize, self._iconSize))
        self.setAutoRaise(True)

    def setIcon(self, icon):  # noqa: N802
        self._iconSource = icon
        self._qicon = toQIcon(icon)
        self.update()

    def setIconSize(self, size):  # noqa: N802
        super().setIconSize(size)
        self._iconSize = size.height() if isinstance(size, QSize) else int(size)
        self.update()

    def paintEvent(self, e):  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = self.rect().adjusted(1, 1, -1, -1)
        dark = isDarkTheme()
        if self.isChecked():
            bg = QColor(41, 241, 255, 46) if dark else QColor(0, 159, 170, 46)
        elif self.underMouse():
            bg = QColor(255, 255, 255, 16) if dark else QColor(0, 0, 0, 16)
        elif self.isDown():
            bg = QColor(255, 255, 255, 26) if dark else QColor(0, 0, 0, 26)
        else:
            bg = None
        if bg is not None:
            painter.setPen(Qt.NoPen)
            painter.setBrush(bg)
            painter.drawRoundedRect(rect, 6, 6)
        size = QSize(self._iconSize, self._iconSize)
        target = QRect(rect.center().x() - size.width() // 2,
                       rect.center().y() - size.height() // 2, size.width(), size.height())
        pix = self.renderPixmap(size)
        if pix is not None and not pix.isNull():
            painter.drawPixmap(target, pix)

    def renderPixmap(self, size: QSize):  # noqa: N802
        """把图标渲染成 pixmap：SVG 源直接读文件渲染，其余退回 ``QIcon.pixmap``。"""
        key = (size.width(), size.height())
        if key in self._pixCache:
            return self._pixCache[key]
        pix = QPixmap()
        source = self._iconSource
        path = source.path() if isinstance(source, PulseIconBase) else ''
        if path:
            renderer = QSvgRenderer(path)
            if renderer.isValid():
                pix = QPixmap(size)
                pix.fill(Qt.transparent)
                painter = QPainter(pix)
                renderer.render(painter)
                painter.end()
        if pix.isNull():
            pix = self._qicon.pixmap(size)
        if pix.isNull():
            pix = self._qicon.pixmap(QSize(64, 64)).scaled(
                size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self._pixCache[key] = pix
        return pix


class ToolBarSurface(QWidget):
    """自绘的工具栏条：系统 ``QToolBar`` 的样式和 Pulse 风格不搭，这里自己排一行。

    和 :class:`~pulseui.ToolBarShell` 一起用；单独用时只要 ``addWidget(widget)`` 就行。
    """

    def __init__(self, parent=None, iconSize: int = 18):
        super().__init__(parent)
        self._iconSize = QSize(int(iconSize), int(iconSize))
        self.setFixedHeight(int(iconSize) + 24)
        self.row = QHBoxLayout(self)
        self.row.setContentsMargins(10, 4, 10, 4)
        self.row.setSpacing(4)

    def paintEvent(self, e):  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(),
                         QColor(DARK_BACKGROUND) if isDarkTheme() else QColor(LIGHT_BACKGROUND))
        painter.setPen(QColor('#3a3a3a') if isDarkTheme() else QColor('#d8dce2'))
        painter.drawLine(0, self.height() - 1, self.width(), self.height() - 1)

    def setIconSize(self, size):  # noqa: N802
        self._iconSize = size if isinstance(size, QSize) else QSize(int(size), int(size))

    def iconSize(self):  # noqa: N802
        return self._iconSize

    def addWidget(self, widget: QWidget, stretch: int = 0):  # noqa: N802
        self.row.addWidget(widget, stretch)
        return widget

    def addStretch(self, stretch: int = 1):  # noqa: N802
        self.row.addStretch(stretch)

    def addSeparator(self):  # noqa: N802
        self.row.addWidget(_ToolSeparator(self))


class ToolBarShell(_ShellMixin, QMainWindow):
    """带工具栏的主窗体：工具栏动作 + 页头 + 页面栈 + 状态条。

    工具栏里可以只放图标动作（``addTool``），也可以往左端/右端塞真控件
    （``addToolBarWidget``），常见用法是左边动作、右端放通道下拉框和搜索框。

    Examples
    --------
    >>> shell = ToolBarShell('产线监视', '线体 A')
    >>> shell.addTool(PulseIcon.PLAY, on_start, '开始采集')
    >>> shell.addSeparator()
    >>> shell.addTool(PulseIcon.SYNC, on_reset, '复位')
    >>> shell.addToolBarWidget(ComboBox())      # 右端挂控件
    >>> shell.addPage('main', scope_page, '示波器')
    """

    def __init__(self, title: str = '', subtitle: str = '', parent=None,
                 footer: dict = None, state=LampState.OFF, iconSize: int = 18):
        super().__init__(parent)
        self._initShellParts(title, subtitle, state, footer)
        self.setWindowTitle(title)

        surface = ShellSurface()
        column = QVBoxLayout(surface)
        column.setContentsMargins(12, 8, 12, 8)
        column.setSpacing(10)
        column.addWidget(self.header)

        self.stack = QStackedWidget(surface)
        self.stackedWidget = self.stack
        column.addWidget(self.stack, 1)
        column.addWidget(self.footer)
        self.setCentralWidget(surface)

        self.toolBar = ToolBarSurface(self, iconSize=iconSize)
        self.toolBar.setObjectName('mainToolBar')
        self.setMenuWidget(self.toolBar)

        self._tools = []
        self._toolWidgets = []
        self._routes = {}

    # -- 工具栏动作 -------------------------------------------------------
    def addTool(self, icon, slot=None, tooltip: str = '', checkable: bool = False,  # noqa: N802
                name: str = ''):
        """加一个图标动作，返回 ``QAction``；``icon`` 传 ``PulseIcon`` 成员或 QIcon。

        按钮本体是自绘的 :class:`TransparentToolButton`，和工具箱、标题栏用同一套图标，
        不受系统工具栏样式影响；返回值仍是 ``QAction``，``triggered`` / ``setChecked`` 照常用。
        """
        if isinstance(icon, str):
            icon = getattr(PulseIcon, icon.strip().upper(), PulseIcon.HOME)
        qicon = toQIcon(icon)
        action = QAction(qicon, tooltip or '', self)
        action.setToolTip(tooltip or '')
        action.setCheckable(bool(checkable))
        if slot is not None:
            action.triggered.connect(slot)
        if name:
            action.setObjectName(name)
            self.register(name, action)

        button = ToolBarActionButton(icon, self.toolBar, buttonSize=32,
                                     iconSize=self.toolBar.iconSize().height())
        button.setToolTip(tooltip or '')
        button.setCheckable(action.isCheckable())
        if action.isCheckable():
            button.toggled.connect(action.setChecked)
            action.changed.connect(lambda: button.setChecked(action.isChecked()))
        button.clicked.connect(lambda *_: action.trigger())
        self.toolBar.addWidget(button)
        self._tools.append(action)
        return action

    def addSeparator(self):  # noqa: N802
        """在工具栏里插一条竖分隔线。"""
        self.toolBar.addSeparator()

    def addToolBarWidget(self, widget: QWidget, pushRight: bool = False):  # noqa: N802
        """把真控件挂进工具栏（``ComboBox`` / ``LineEdit`` / ``StatusLamp`` 都行）。

        ``pushRight=True`` 时先在前面垫一个弹性空隙，控件就贴到工具栏右端；
        蓝图里的 ``options_bar`` 走的就是这条路。
        """
        if pushRight:
            self.toolBar.addStretch(1)
        self.toolBar.addWidget(widget)
        self._toolWidgets.append(widget)
        return widget

    @staticmethod
    def makeToolBarStretch(widget: QWidget) -> QWidget:
        """把控件包成"占满剩余宽度、内容靠右"的容器，挂到工具栏里就贴右边。"""
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        row.addStretch(1)
        row.addWidget(widget)
        return holder

    def toolActions(self) -> list:
        return list(self._tools)

    def toolWidgets(self) -> list:
        return list(self._toolWidgets)

    def setToolBarVisible(self, on: bool):  # noqa: N802
        self.toolBar.setVisible(bool(on))

    # -- 页面 -------------------------------------------------------------
    def addPage(self, route: str, widget: QWidget, title: str = '', icon=None,
                position=None, transparent: bool = False):
        """挂一页到页面栈，返回控件本身；工具栏动作自己调 ``goto(route)``。"""
        widget.setObjectName(route)
        self.stack.addWidget(widget)
        self._routes[route] = widget
        self.register(route, widget)
        return widget

    def goto(self, route: str) -> None:
        if route not in self._routes:
            raise KeyError('unknown page: %r' % route)
        self.stack.setCurrentWidget(self._routes[route])

    def pages(self) -> list:
        return list(self._routes)


class DockShell(_ShellMixin, QMainWindow):
    """可停靠工作台：中央标签页 + 四向 ``QDockWidget``，VS / Qt Creator 那种布局。

    Examples
    --------
    >>> shell = DockShell('通道监视', '线体 A')
    >>> shell.addPage('scope', scope_page, '示波器')
    >>> shell.addDock('right', '通道参数', params, size=300)
    """

    def __init__(self, title: str = '', subtitle: str = '', parent=None,
                 footer: dict = None, state=LampState.OFF):
        super().__init__(parent)
        self._initShellParts(title, subtitle, state, footer)
        self.setWindowTitle(title)

        surface = ShellSurface()
        column = QVBoxLayout(surface)
        column.setContentsMargins(12, 8, 12, 8)
        column.setSpacing(10)
        column.addWidget(self.header)

        self.tabs = QTabWidget(surface)
        self.tabs.setDocumentMode(True)
        self.stack = self.tabs
        self.stackedWidget = self.tabs
        column.addWidget(self.tabs, 1)
        column.addWidget(self.footer)
        self.setCentralWidget(surface)

        self._routes = {}
        self._docks = {}
        self.applyNativeTheme()
        self.applyTabTheme()
        from ..core.config import qconfig
        qconfig.themeChangedFinished.connect(self.applyNativeTheme)
        qconfig.themeChangedFinished.connect(self.applyTabTheme)

    # -- 主题 -------------------------------------------------------------
    def applyTabTheme(self) -> None:
        """中央页签条按主题上色：深色下不写就会出现一条惨白标签栏。"""
        from ..theme.style_sheet import themeColor

        dark = isDarkTheme()
        text = '#c9c9c9' if dark else '#3a3f45'
        accent = themeColor().name()
        self.tabs.setStyleSheet(
            'QTabWidget::pane{border:none;background:transparent;}'
            'QTabBar{background:transparent;}'
            'QTabBar::tab{background:transparent;color:%s;padding:6px 14px;'
            'border:none;border-bottom:2px solid transparent;font-size:13px;}'
            'QTabBar::tab:hover{color:%s;}'
            'QTabBar::tab:selected{color:%s;border-bottom-color:%s;}'
            % (text, accent, accent, accent))
        for dock in self._docks.values():
            dock.setStyleSheet('QDockWidget{background:%s;}'
                               % ('#232323' if dark else '#ffffff'))

    # -- 中央标签页 -------------------------------------------------------
    def addPage(self, route: str, widget: QWidget, title: str = '', icon=None,
                position=None, transparent: bool = False, closable: bool = True):
        widget.setObjectName(route)
        index = self.tabs.addTab(widget, title or route)
        if not closable:
            self.tabs.tabBar().setTabButton(index, self.tabs.tabBar().RightSide, None)
        self._routes[route] = widget
        self.register(route, widget)
        return widget

    def goto(self, route: str) -> None:
        if route not in self._routes:
            raise KeyError('unknown page: %r' % route)
        self.tabs.setCurrentWidget(self._routes[route])

    def pages(self) -> list:
        return list(self._routes)

    # -- 停靠面板 ---------------------------------------------------------
    def addDock(self, area: str, title: str, widget: QWidget, size: int = None,
                name: str = '', allowed: tuple = None):
        """加一个可停靠面板：``area`` 取 left / right / bottom / top。"""
        key = (area or 'right').lower()
        if key not in _DOCK_AREAS:
            raise ValueError('unknown dock area: %r' % area)
        dock = QDockWidget(title, self)
        dock.setObjectName(name or title)
        dock.setWidget(widget)
        if title:                       # 自绘标题条：默认标题栏字号会被裁掉半个字
            bar = QLabel(title, dock)
            bar.setContentsMargins(10, 5, 10, 5)
            bar.setStyleSheet('QLabel{background:transparent;font-size:13px;'
                              'font-weight:600;color:palette(text);}')
            dock.setTitleBarWidget(bar)
        if allowed:
            dock.setAllowedAreas(allowed)
        self.addDockWidget(_DOCK_AREAS[key], dock)
        if size:
            if key in ('left', 'right'):
                widget.setMinimumWidth(int(size))
                dock.setMinimumWidth(int(size))
            else:
                widget.setMinimumHeight(max(40, int(size) - 26))
                dock.setMinimumHeight(int(size))
        self._docks[name or title] = dock
        if name:
            self.register(name, dock)
        self.applyTabTheme()
        return dock

    def dock(self, name: str):
        return self._docks.get(name)

    def docks(self) -> dict:
        return dict(self._docks)

    def toggleDock(self, name: str):  # noqa: N802
        dock = self._docks.get(name)
        if dock is None:
            raise KeyError('unknown dock: %r' % name)
        dock.setVisible(not dock.isVisible())
        return dock


class StudioShell(_ShellMixin, QMainWindow):
    """编辑器式主窗体：工具箱 + 画布 + 右侧面板列（PS / 剪辑软件那种）。

    Examples
    --------
    >>> shell = StudioShell('波形标注', '工位 3')
    >>> shell.addTool(PulseIcon.SEARCH, on_pick, '选择')
    >>> shell.setCanvas(scope)
    >>> shell.addPanel('属性', props, size=280)
    """

    def __init__(self, title: str = '', subtitle: str = '', parent=None,
                 footer: dict = None, state=LampState.OFF, toolWidth: int = 46,
                 panelWidth: int = 280):
        super().__init__(parent)
        self._initShellParts(title, subtitle, state, footer)
        self.setWindowTitle(title)

        surface = ShellSurface()
        column = QVBoxLayout(surface)
        column.setContentsMargins(12, 8, 12, 8)
        column.setSpacing(8)
        column.addWidget(self.header)

        self.optionsBar = QWidget(surface)
        self.optionsLayout = QHBoxLayout(self.optionsBar)
        self.optionsLayout.setContentsMargins(2, 0, 2, 0)
        self.optionsLayout.setSpacing(8)
        self.optionsBar.setVisible(False)
        column.addWidget(self.optionsBar)

        self.splitter = QSplitter(Qt.Horizontal, surface)
        self.splitter.setChildrenCollapsible(False)

        # 左：工具箱
        self.toolBox = SimpleCardWidget(self.splitter)
        self.toolBox.setBorderRadius(10)
        self.toolBox.setFixedWidth(toolWidth)
        self.toolLayout = QVBoxLayout(self.toolBox)
        self.toolLayout.setContentsMargins(5, 6, 5, 6)
        self.toolLayout.setSpacing(4)
        self.toolLayout.addStretch(1)
        self.splitter.addWidget(self.toolBox)

        # 中：画布
        self.canvas = ShellSurface(self.splitter)
        self.splitter.addWidget(self.canvas)

        # 右：面板列
        self.panelColumn = QWidget(self.splitter)
        self.panelLayout = QVBoxLayout(self.panelColumn)
        self.panelLayout.setContentsMargins(0, 0, 0, 0)
        self.panelLayout.setSpacing(8)
        self.panelLayout.addStretch(1)
        self.panelColumn.setMinimumWidth(panelWidth)
        self.splitter.addWidget(self.panelColumn)

        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setStretchFactor(2, 0)
        self.splitter.setSizes([toolWidth, 640, panelWidth])

        column.addWidget(self.splitter, 1)
        column.addWidget(self.footer)
        self.setCentralWidget(surface)

        self._tools = []
        self._panels = {}

    # -- 工具箱 -----------------------------------------------------------
    def addTool(self, icon, slot=None, tooltip: str = '', checkable: bool = False,
                name: str = ''):
        """往左侧工具箱加一个图标按钮（``icon`` 传 ``PulseIcon`` 成员名或图标）。"""
        if isinstance(icon, str):
            icon = getattr(PulseIcon, icon.strip().upper(), PulseIcon.HOME)
        button = TransparentToolButton(icon)
        button.setFixedSize(34, 34)
        button.setCheckable(bool(checkable))
        if slot is not None:
            button.clicked.connect(slot)
        if tooltip:
            button.setToolTip(tooltip)
        if name:
            button.setObjectName(name)
            self.register(name, button)
        self.toolLayout.insertWidget(self.toolLayout.count() - 1, button)
        self._tools.append(button)
        return button

    def tools(self) -> list:
        return list(self._tools)

    def setActiveTool(self, index: int):  # noqa: N802
        """按顺序点亮一个工具按钮（互斥）。"""
        for i, button in enumerate(self._tools):
            button.setChecked(i == index)

    # -- 画布 / 选项条 / 面板 ---------------------------------------------
    def setCanvas(self, widget: QWidget):  # noqa: N802
        """把中间画布换成任意控件（保留一个主题底色外壳）。"""
        layout = QVBoxLayout(self.canvas)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.addWidget(widget)
        self._canvasWidget = widget
        return widget

    def canvasWidget(self):  # noqa: N802
        return getattr(self, '_canvasWidget', None)

    def setOptionsBar(self, widget: QWidget):  # noqa: N802
        """顶部工具选项条：把一排按钮 / 输入框塞进去。"""
        self.optionsLayout.addWidget(widget)
        self.optionsBar.setVisible(True)
        return widget

    def addPanel(self, title: str, widget: QWidget, size: int = None, name: str = '',
                 stretch: int = 0):  # noqa: N802
        """右侧加一块面板（标题卡片 + 内容），返回卡片。"""
        card = SimpleCardWidget(self.panelColumn)
        card.setBorderRadius(10)
        cardLayout = QVBoxLayout(card)
        cardLayout.setContentsMargins(12, 10, 12, 10)
        cardLayout.setSpacing(8)
        titleLabel = StrongBodyLabel(title)
        titleLabel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        cardLayout.addWidget(titleLabel)
        cardLayout.addWidget(widget, 1)
        self.panelLayout.insertWidget(self.panelLayout.count() - 1, card, stretch)
        if size:
            card.setMinimumHeight(int(size))
        self._panels[name or title] = card
        if name:
            self.register(name, card)
        return card

    def panel(self, name: str):
        return self._panels.get(name)

    def panels(self) -> dict:
        return dict(self._panels)


class TrayShell(_ShellMixin, QMainWindow):
    """托盘常驻的小工具：主窗可显示/隐藏，退出走托盘菜单。

    关窗默认只是收进托盘（``quitOnClose=False``），这样"最小化到托盘"不用自己写。

    Examples
    --------
    >>> shell = TrayShell('采集助手', tooltip='声学采集 · 待机')
    >>> shell.setMainWidget(body)
    >>> shell.addTrayAction('设置', open_settings)
    >>> shell.start()
    """

    def __init__(self, title: str = '', subtitle: str = '', parent=None,
                 footer: dict = None, state=LampState.OFF, tooltip: str = '',
                 quitOnClose: bool = False):
        super().__init__(parent)
        self._initShellParts(title, subtitle, state, footer)
        self.setWindowTitle(title)
        self._quitOnClose = bool(quitOnClose)
        self._quitting = False

        surface = ShellSurface()
        column = QVBoxLayout(surface)
        column.setContentsMargins(12, 8, 12, 8)
        column.setSpacing(10)
        column.addWidget(self.header)
        self.bodyLayout = QVBoxLayout()
        self.bodyLayout.setContentsMargins(0, 0, 0, 0)
        self.bodyLayout.setSpacing(8)
        column.addLayout(self.bodyLayout, 1)
        column.addWidget(self.footer)
        self.setCentralWidget(surface)
        self._body = None

        self.tray = QSystemTrayIcon(self)
        self.tray.setToolTip(tooltip or title)
        self.trayMenu = QMenu()
        self.tray.setContextMenu(self.trayMenu)
        self._trayActions = []

        show = self.trayMenu.addAction('显示主界面')
        show.triggered.connect(self.showWindow)
        self._trayActions.append(show)
        self.tray.activated.connect(self._onTrayActivated)

    # -- 主界面 -----------------------------------------------------------
    def setMainWidget(self, widget: QWidget):  # noqa: N802
        """给主窗装一块内容（``ShellSurface`` 之外的部分由它填满）。"""
        if self._body is not None:
            self.bodyLayout.removeWidget(self._body)
            self._body.deleteLater()
        self._body = widget
        self.bodyLayout.addWidget(widget, 1)
        return widget

    def mainWidget(self):  # noqa: N802
        return self._body

    def setTrayIcon(self, icon):  # noqa: N802
        """``icon`` 传 ``QIcon`` 或 ``PulseIcon`` 成员。"""
        icon = toQIcon(icon)
        self.tray.setIcon(icon)
        self.setWindowIcon(icon)
        return self.tray

    def setToolTip(self, text: str):  # noqa: N802
        self.tray.setToolTip(text)

    # -- 托盘菜单 ---------------------------------------------------------
    def addTrayAction(self, text: str, slot=None, checkable: bool = False,  # noqa: N802
                      separator: bool = False, name: str = ''):
        if separator:
            self.trayMenu.addSeparator()
        action = QAction(text, self)
        action.setCheckable(bool(checkable))
        if slot is not None:
            action.triggered.connect(slot)
        if name:
            action.setObjectName(name)
        self.trayMenu.insertAction(self._quitAction(), action)
        self._trayActions.append(action)
        if name:
            self.register(name, action)
        return action

    def trayActions(self) -> list:  # noqa: N802
        return list(self._trayActions)

    def _quitAction(self):  # noqa: N802
        if not hasattr(self, '_quit_action'):
            self._quit_action = QAction('退出', self)
            self._quit_action.triggered.connect(self.quit)
            self.trayMenu.addAction(self._quit_action)
        return self._quit_action

    # -- 显示 / 隐藏 / 通知 ------------------------------------------------
    def start(self):
        """显示托盘图标（主窗先不弹）。"""
        self.tray.show()
        return self

    def showWindow(self):  # noqa: N802
        self.showNormal()
        self.raise_()
        self.activateWindow()
        return self

    def hideWindow(self):  # noqa: N802
        self.hide()
        return self

    def toggleWindow(self):  # noqa: N802
        if self.isVisible():
            return self.hideWindow()
        return self.showWindow()

    def notify(self, title: str, message: str = '', msecs: int = 3000):
        """弹一个系统托盘通知。"""
        self.tray.showMessage(title, message, QSystemTrayIcon.Information, int(msecs))

    def quit(self):
        """真正退出：先放行 closeEvent，再退出程序。"""
        self._quitting = True
        self.tray.hide()
        self.close()

    def closeEvent(self, e):  # noqa: N802
        if self._quitOnClose or self._quitting:
            e.accept()
            return
        e.ignore()
        self.hide()

    def _onTrayActivated(self, reason):  # noqa: N802
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.toggleWindow()













