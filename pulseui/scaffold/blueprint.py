# coding: utf-8
"""蓝图：用一份 JSON 描述上位机界面，机器可读、人可改、AI 可直接写。

三个入口：

``schema()``
    导出机器可读清单：两个壳的用途、布局类型、控件白名单（带构造签名与常用动作）、
    完整示例与调用约定。AI 不用看界面，读这份清单就能直接产出蓝图。

``build(spec)``
    运行时按蓝图建窗口，返回 ``HostShell`` / ``PanelShell``。

``exportPython(spec)``
    把蓝图翻成一份可直接运行的 ``.py``：控件、布局、属性都落成静态代码，
    之后业务逻辑自己往里填。

蓝图的控件写法就是"类名 + 构造参数"，构造函数里没有的键自动转成 ``setXxx``，
所以 ``{"widget": "BarMeter", "text": "负载", "maximum": 100, "value": 62}``
等价于 ``BarMeter(text='负载', maximum=100).setValue(62)``。
"""
import inspect

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QGridLayout, QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from ..icons.icon import PulseIcon
from ..theme.style_sheet import Theme, setTheme
from ..widgets.basic.button import (PrimaryPushButton, PushButton, ToolButton,
                                    TransparentPushButton)
from ..widgets.basic.check_box import CheckBox
from ..widgets.basic.combo_box import ComboBox
from ..widgets.basic.label import (BodyLabel, CaptionLabel, LargeTitleLabel, StrongBodyLabel,
                                   SubtitleLabel, TitleLabel)
from ..widgets.basic.line_edit import LineEdit, SearchLineEdit
from ..widgets.basic.progress_bar import ProgressBar
from ..widgets.basic.progress_ring import ProgressRing
from ..widgets.basic.slider import Slider
from ..widgets.basic.spin_box import SpinBox
from ..widgets.basic.switch_button import SwitchButton
from ..widgets.container.card_widget import HeaderCardWidget, SimpleCardWidget
from ..widgets.container.table_view import TableWidget
from ..widgets.industrial.bar_meter import BarMeter
from ..widgets.industrial.cycle_timer import CycleTimer
from ..widgets.industrial.dial_gauge import DialGauge
from ..widgets.industrial.level_meter import LevelMeter
from ..widgets.industrial.signal_tower import SignalTower
from ..widgets.industrial.spectrum_bars import SpectrumBars
from ..widgets.industrial.status_lamp import LampState, StatusLamp
from ..widgets.industrial.tank_gauge import TankGauge
from ..widgets.industrial.trend_chart import TrendChart
from ..widgets.industrial.verdict_panel import VerdictPanel
from ..widgets.industrial.alarm_bar import AlarmBar
from ..widgets.industrial.ct_histogram import CTHistogram
from ..widgets.pulse.beacon import PulseBeacon
from ..widgets.pulse.mark import PulseMark
from ..widgets.pulse.ring import PulseRing
from ..widgets.pulse.scope import WaveScope
from ..widgets.pulse.train import PulseTrain
from .shell import HostShell, PanelShell, _state
from .shells import DockShell, MenuShell, StudioShell, ToolBarShell, TrayShell

#: 六种壳：蓝图 ``spec['shell']`` 的取值与一句话用途（schema 里原样给 AI）。
SHELLS = {
    'host': '多页上位机：左侧导航 + 页头 + 页面栈 + 状态条，适合总览/工位/参数分页',
    'panel': '单页工位面板：页头 + 内容区 + 状态条，无导航，适合一工位一窗口',
    'menu': '菜单栏主窗体：顶部菜单 + 页头 + 页面栈 + 状态条，传统桌面上位机',
    'toolbar': '工具栏主窗体：顶部图标动作 + 页头 + 页面栈 + 状态条，右端可挂下拉框',
    'dock': '可停靠工作台：中央标签页 + 四周停靠面板，VS / Qt Creator 式多面板布局',
    'studio': '编辑器式：左侧工具箱 + 中央画布 + 右侧面板列 + 顶部工具选项条',
    'tray': '托盘小工具：常驻托盘 + 主窗显示/隐藏 + 托盘菜单 + 系统通知',
}

#: 蓝图允许引用的控件白名单；加控件只改这张表，schema / build / export 自动跟上。
WIDGETS = {
    'CaptionLabel': CaptionLabel,
    'BodyLabel': BodyLabel,
    'StrongBodyLabel': StrongBodyLabel,
    'SubtitleLabel': SubtitleLabel,
    'TitleLabel': TitleLabel,
    'LargeTitleLabel': LargeTitleLabel,
    'PushButton': PushButton,
    'PrimaryPushButton': PrimaryPushButton,
    'TransparentPushButton': TransparentPushButton,
    'ToolButton': ToolButton,
    'LineEdit': LineEdit,
    'SearchLineEdit': SearchLineEdit,
    'ComboBox': ComboBox,
    'Slider': Slider,
    'CheckBox': CheckBox,
    'SwitchButton': SwitchButton,
    'SpinBox': SpinBox,
    'ProgressBar': ProgressBar,
    'ProgressRing': ProgressRing,
    'TableWidget': TableWidget,
    'SimpleCardWidget': SimpleCardWidget,
    'HeaderCardWidget': HeaderCardWidget,
    'StatusLamp': StatusLamp,
    'SignalTower': SignalTower,
    'DialGauge': DialGauge,
    'TankGauge': TankGauge,
    'BarMeter': BarMeter,
    'TrendChart': TrendChart,
    'LevelMeter': LevelMeter,
    'SpectrumBars': SpectrumBars,
    'VerdictPanel': VerdictPanel,
    'CycleTimer': CycleTimer,
    'AlarmBar': AlarmBar,
    'CTHistogram': CTHistogram,
    'PulseRing': PulseRing,
    'PulseBeacon': PulseBeacon,
    'PulseTrain': PulseTrain,
    'PulseMark': PulseMark,
    'WaveScope': WaveScope,
}

#: 控件专属的便利键，schema 里一并告诉 AI（不用去猜 setter 名）。
HINTS = {
    'StatusLamp': {'state': 'run / ok / warning / error / idle / off；text 是灯旁的说明'},
    'SignalTower': {'red': '布尔', 'amber': '布尔', 'green': '布尔', 'buzzer': '布尔'},
    'CheckBox': {'checked': '布尔，等价于 setChecked'},
    'SwitchButton': {'checked': '布尔，等价于 setChecked'},
    'SpinBox': {'value': 'setValue；minimum / maximum 也是构造后可设的键'},
    'ProgressBar': {'value': '0..100，setValue'},
    'ProgressRing': {'value': '0..100，setValue'},
    'ComboBox': {'items': "不要直接写 items，用 calls: [['addItems', [['A', 'B']]]]"},
    'TableWidget': {'calls': "先用 calls 建表：['setColumnCount', [3]]、"
                              "['setHorizontalHeaderLabels', [['通道', '增益', '阈值']]]"},
    'BarMeter': {'value': 'setValue，0..maximum'},
    'DialGauge': {'value': 'setValue，0..maximum'},
    'TankGauge': {'value': 'setValue，0..maximum'},
    'LevelMeter': {'value': 'setValue，dB，常用 -60..0'},
    'SpectrumBars': {'value': 'setValue，传 dB 数组'},
    'TrendChart': {'series': '点数数组，按时间顺序进通道 0'},
    'VerdictPanel': {'verdict': "ok / ng，等价于 setVerdict('ok')"},
    'CycleTimer': {'elapsed': '秒数，等价于 setElapsed'},
    'AlarmBar': {'level': 'info / ok / warning / error，决定色条与图标', 'count': '未处理条数，0 不显示'},
    'CTHistogram': {'samples': '节拍样本数组（列表）', 'target': 'CT 上限，超限柱染红'},
    'WaveScope': {'kind': 'sin / square / tri / saw / pulse / noise / chirp / ecg',
                  'channels': '1..4', 'timeBase': '秒/格', 'triggerLevel': '0..1 或 null'},
    'PushButton': {'icon': 'PulseIcon 成员名，如 "PLAY"'},
    'PrimaryPushButton': {'icon': 'PulseIcon 成员名，如 "PLAY"'},
}

LAYOUTS = ('row', 'column', 'grid', 'card', 'absolute')

_ALIGN = {
    'left': 'Qt.AlignLeft | Qt.AlignVCenter',
    'center': 'Qt.AlignCenter',
    'right': 'Qt.AlignRight | Qt.AlignVCenter',
    'top': 'Qt.AlignTop',
    'bottom': 'Qt.AlignBottom',
}

#: 这些键不参与构造，而是控件挂上去之后的动作或尺寸。
_SIMPLE = ('widget', 'name', 'calls', 'series', 'tooltip', 'stretch', 'align', 'row_span',
           'column_span', 'x', 'y')
_SIZES = (('width', 'setFixedWidth'), ('height', 'setFixedHeight'),
          ('min_width', 'setMinimumWidth'), ('min_height', 'setMinimumHeight'),
          ('max_width', 'setMaximumWidth'), ('max_height', 'setMaximumHeight'))


def _signature(cls) -> dict:
    """取一个类的构造参数清单（跳过 self/parent），schema 与拆分逻辑共用。"""
    try:
        sig = inspect.signature(cls.__init__)
    except (ValueError, TypeError):
        return {}
    params = {}
    for name, param in sig.parameters.items():
        if name in ('self', 'parent'):
            continue
        default = param.default
        if default is inspect.Parameter.empty:
            params[name] = ''
        elif isinstance(default, (int, float, str, bool)) or default is None:
            params[name] = default
        else:
            params[name] = str(default)
    return params


def widgetSpecs() -> dict:
    """全部可用控件的构造签名与便利键。"""
    return {name: {'kwargs': _signature(cls), 'hints': HINTS.get(name, {})}
            for name, cls in WIDGETS.items()}


def schema() -> dict:
    """机器可读的界面清单：给 AI 直接读，不用看界面。"""
    return {
        'version': 2,
        'shells': SHELLS,
        'layouts': {
            'row': '横排，items 依次放，可给 stretch',
            'column': '竖排，items 依次放，可给 stretch',
            'grid': '网格，需要 columns，items 按顺序填格，可给 row_span / column_span',
            'card': '圆角卡片，用 title / subtitle 起头，内容放进它自己的 layout',
        },
        'item': {
            'widget': 'WIDGETS 里的类名',
            'name': '同名 objectName，之后用 shell.widget(name) 取',
            '其余键': '构造参数优先，否则 setXxx；state/icon 走枚举',
            'calls': "['method', [args...]]，例如 ['setThresholds', [[0, 80, '#1f7a3d']]]",
            'series': 'TrendChart 的初始数据点',
            'stretch/align/row_span/column_span': '摆放',
            'width/height/min_*/max_*': '尺寸，单位 px',
        },
        'spec': {
            'version': 2,
            'shell': 'host | panel | menu | toolbar | dock | studio | tray',
            'title': '窗口标题（托盘壳里是主窗标题）',
            'subtitle': '页头副标题',
            'size': '[宽, 高]',
            'theme': 'light | dark',
            'state': '页头状态灯：off/idle/run/ok/warning/error',
            'footer': {'left': '状态文本', 'right': '版本号', 'clock': 'true 显示时钟'},
            'commands': [{'text': '按钮文字', 'primary': True, 'icon': 'PLAY',
                          'command': 'btn_start'}],
            'pages': [{'route': 'overview', 'title': '总览', 'icon': 'HOME',
                       'layout': '<布局>'}],
            'layout': 'panel 专用：顶层内容布局',
            'menus': 'menu 壳专用：[{title, actions: [{text, command, shortcut, checkable}]}]',
            'toolbar': 'toolbar 壳专用：[{icon, tooltip, command, checkable}]，'
                       '{"separator": true} 插竖分隔线',
            'icon_size': 'toolbar 壳专用：工具栏图标像素，默认 18',
            'docks': 'dock 壳专用：[{area: left|right|bottom|top, title, size, name, layout}]',
            'tools': 'studio 壳专用：[{icon, tooltip, command, checkable}]（左侧工具箱）',
            'options_bar': 'studio 壳专用：顶部选项条布局；toolbar 壳里变工具栏右端控件条',
            'canvas': 'studio 壳专用：{layout}，中央画布内容',
            'panels': 'studio 壳专用：[{title, size, name, layout}]（右侧面板列）',
            'tray': 'tray 壳专用：{tooltip, icon, quit_on_close, actions: [{text, command}]}',
            'main': 'tray 壳专用：{layout}，主窗内容',
        },
        'widgets': widgetSpecs(),
        'example': EXAMPLE,
    }


def _pulseIcon(value):
    """``'PLAY'`` -> ``PulseIcon.PLAY``。"""
    if isinstance(value, str):
        icon = getattr(PulseIcon, value.strip().upper(), None)
        if icon is None:
            raise ValueError('unknown PulseIcon: %r' % value)
        return icon
    return value


def splitProps(cls, props: dict):
    """把条目拆成 (构造 kwargs, 事后 setter)。

    ``icon`` 转 ``PulseIcon`` 成员，``StatusLamp.state`` 转 ``LampState``，
    其余键在构造参数里就走构造，不在就走 ``setXxx``。
    """
    params = _signature(cls)
    kwargs, pending = {}, {}
    for key, value in props.items():
        if key in _SIMPLE or key in [name for name, _ in _SIZES]:
            continue
        if key == 'icon':
            pending['icon'] = _pulseIcon(value)
            continue
        if key == 'state' and issubclass(cls, StatusLamp):
            value = _state(value)
        if key in params:
            kwargs[key] = value
        else:
            pending[key] = value
    return kwargs, pending


def makeWidget(entry: dict) -> QWidget:
    """按一条蓝图条目建控件：构造、属性、尺寸、初始数据、附加调用。"""
    name = entry.get('widget')
    cls = WIDGETS.get(name)
    if cls is None:
        raise ValueError('unknown widget: %r' % name)

    kwargs, pending = splitProps(cls, entry)
    widget = cls(**kwargs)

    if entry.get('name'):
        widget.setObjectName(entry['name'])
    if entry.get('tooltip'):
        widget.setToolTip(entry['tooltip'])

    for key, value in pending.items():
        if key == 'icon':
            widget.setIcon(value)
            continue
        setter = 'set' + key[:1].upper() + key[1:]
        if not hasattr(widget, setter):
            raise ValueError('%s has no setter for %r' % (name, key))
        getattr(widget, setter)(value)

    for value in entry.get('series', []):
        widget.append(value)

    for call in entry.get('calls', []):
        method = call[0]
        args = call[1] if len(call) > 1 else []
        if not hasattr(widget, method):
            raise ValueError('%s has no method %r' % (name, method))
        getattr(widget, method)(*args)

    for key, setter in _SIZES:
        if entry.get(key):
            getattr(widget, setter)(int(entry[key]))
    return widget


def _layoutOf(spec: dict):
    kind = spec.get('type', 'column')
    if kind == 'row':
        return QHBoxLayout()
    if kind == 'grid':
        return QGridLayout()
    if kind == 'column':
        return QVBoxLayout()
    raise ValueError('unknown layout: %r' % kind)


def _headLabel(cls, text: str):
    """卡片标题这类单行文字：垂直方向别被卡片剩余高度拉长。"""
    label = cls(text)
    label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
    return label


def _buildCard(spec: dict, shell):
    """建一张卡片：标题行 + 内容布局。``fill`` 为真时内容撑满卡片。"""
    frame = SimpleCardWidget()
    frame.setBorderRadius(int(spec.get('radius', 10)))
    if spec.get('name'):
        shell.register(spec['name'], frame)

    layout = QVBoxLayout(frame)
    margin = int(spec.get('margin', 16))
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(int(spec.get('spacing', 10)))

    if spec.get('title'):
        head = QHBoxLayout()
        head.setSpacing(8)
        head.addWidget(_headLabel(StrongBodyLabel, spec['title']))
        if spec.get('subtitle'):
            head.addWidget(_headLabel(CaptionLabel, spec['subtitle']))
        head.addStretch(1)
        layout.addLayout(head)

    if spec.get('layout'):
        fill = bool(spec.get('fill', False))
        if spec['layout'].get('type') == 'absolute':
            raise ValueError('卡片里不支持 absolute 布局，请用 row / column / grid')
        layout.addLayout(buildLayout(spec['layout'], shell), 1 if fill else 0)
        if not fill:
            layout.addStretch(1)
    return frame


def buildLayout(spec: dict, shell):
    """递归建布局，返回布局对象。"""
    layout = _layoutOf(spec)
    layout.setContentsMargins(*[int(v) for v in spec.get('margins', [0, 0, 0, 0])])
    layout.setSpacing(int(spec.get('spacing', 8)))

    columns = max(1, int(spec.get('columns', 2)))
    index = 0
    for item in spec.get('items', []):
        kind = item.get('type')
        if kind == 'stretch' and 'widget' not in item and 'card' not in item:
            if isinstance(layout, QGridLayout):
                layout.setRowStretch(index, 1)
            else:
                layout.addStretch(1)
            continue
        if kind and 'widget' not in item and 'card' not in item:
            nested = buildLayout(item, shell)
            if isinstance(layout, QGridLayout):
                layout.addLayout(nested, index // columns, index % columns)
            else:
                layout.addLayout(nested, int(item.get('stretch', 0)))
            index += 1
            continue

        isCard = 'card' in item
        widget = _buildCard(item['card'], shell) if isCard else makeWidget(item)
        if not isCard and item.get('name'):
            shell.register(item['name'], widget)

        # 卡片的布局键写在 card 里（stretch / row_span / column_span / 尺寸），
        # 与普通控件同样生效；否则 grid 跨列、行内拉伸都摆不动。
        props = item['card'] if isCard else item
        if isCard:
            for key, setter in _SIZES:
                if props.get(key):
                    getattr(widget, setter)(int(props[key]))

        if isinstance(layout, QGridLayout):
            row, column = index // columns, index % columns
            layout.addWidget(widget, row, column,
                             int(props.get('row_span', 1)), int(props.get('column_span', 1)))
        else:
            align = _ALIGN_RUNTIME.get(props.get('align', ''))
            stretch = int(props.get('stretch', 0))
            if align is None:
                layout.addWidget(widget, stretch)
            else:
                layout.addWidget(widget, stretch, align)
        index += 1
    return layout


_ALIGN_RUNTIME = {
    'left': Qt.AlignLeft | Qt.AlignVCenter,
    'center': Qt.AlignCenter,
    'right': Qt.AlignRight | Qt.AlignVCenter,
    'top': Qt.AlignTop,
    'bottom': Qt.AlignBottom,
}


def buildAbsolute(spec: dict, shell):
    """自由摆放：按 ``x / y / width / height`` 把控件丢进一块空白画布。

    Designer 摆出来的界面就是这种布局；``width`` / ``height`` 也写进画布尺寸下限。
    """
    holder = QWidget()
    holder.setMinimumSize(int(spec.get('width', 0)), int(spec.get('height', 0)))
    for item in spec.get('items', []):
        widget = makeWidget(item)
        if item.get('name'):
            shell.register(item['name'], widget)
        size = widget.sizeHint()
        widget.setParent(holder)
        widget.setGeometry(int(item.get('x', 0)), int(item.get('y', 0)),
                           int(item.get('width', size.width())),
                           int(item.get('height', size.height())))
        widget.show()
    return holder


def _pageBody(spec: dict, shell, margins: int = 12):
    """页面容器：外面留一圈边距，里面是蓝图布局；absolute 布局不留边距。"""
    body = QWidget()
    outer = QVBoxLayout(body)
    if spec.get('type') == 'absolute':
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(buildAbsolute(spec, shell), 1)
        return body
    outer.setContentsMargins(margins, margins, margins, margins)
    outer.addLayout(buildLayout(spec, shell))
    return body


def populate(shell, spec: dict):
    """把蓝图里的命令、页面、菜单、停靠面板、工具箱、托盘动作灌进一个已建好的壳。"""
    for command in spec.get('commands', []):
        shell.addCommand(command.get('text', ''), None,
                         bool(command.get('primary', False)),
                         _pulseIcon(command['icon']) if command.get('icon') else None,
                         command.get('command', ''))

    # 菜单壳：先把菜单栏立起来，动作的槽由业务层自己接
    for menu in spec.get('menus', []) if hasattr(shell, 'addMenu') else []:
        qmenu = shell.addMenu(menu.get('title', ''))
        for action in menu.get('actions', []):
            shell.addMenuAction(qmenu, action.get('text', ''), None,
                                action.get('shortcut', ''),
                                bool(action.get('checkable', False)),
                                bool(action.get('separator', False)),
                                action.get('command', ''))

    for page in spec.get('pages', []):
        layout = page.get('layout', {'type': 'column'})
        shell.addPage(page.get('route', ''), _pageBody(layout, shell),
                      page.get('title', ''), page.get('icon', 'HOME'))

    # 工具栏壳：一排图标动作（``separator`` 为真时插竖分隔线）
    for tool in spec.get('toolbar', []):
        if tool.get('separator') or tool.get('text') == '-':
            shell.addSeparator()
            continue
        shell.addTool(tool.get('icon', 'HOME'), None, tool.get('tooltip', ''),
                      bool(tool.get('checkable', False)), tool.get('command', ''))

    # 停靠壳：四周的可停靠面板
    for dock in spec.get('docks', []) if hasattr(shell, 'addDock') else []:
        body = _pageBody(dock.get('layout', {'type': 'column'}), shell, margins=0)
        shell.addDock(dock.get('area', 'right'), dock.get('title', ''), body,
                      dock.get('size'), dock.get('name', ''))

    # 编辑器壳：工具箱 -> 选项条 -> 画布 -> 右侧面板
    for tool in spec.get('tools', []) if hasattr(shell, 'addTool') else []:
        shell.addTool(tool.get('icon', 'HOME'), None, tool.get('tooltip', ''),
                      bool(tool.get('checkable', False)), tool.get('command', ''))
    if spec.get('options_bar'):
        body = _pageBody(spec['options_bar'], shell, margins=0)
        if hasattr(shell, 'setOptionsBar'):
            shell.setOptionsBar(body)
        elif hasattr(shell, 'addToolBarWidget'):     # 工具栏壳：右端挂一排控件
            shell.addToolBarWidget(body, pushRight=True)
    if spec.get('canvas'):
        shell.setCanvas(_pageBody(spec['canvas'], shell, margins=0))
    for panel in spec.get('panels', []) if hasattr(shell, 'addPanel') else []:
        body = _pageBody(panel.get('layout', {'type': 'column'}), shell, margins=0)
        shell.addPanel(panel.get('title', ''), body, panel.get('size'), panel.get('name', ''))

    # 托盘壳：主窗内容 + 托盘菜单
    tray = spec.get('tray', {})
    if tray and hasattr(shell, 'addTrayAction'):
        if tray.get('tooltip'):
            shell.setToolTip(tray['tooltip'])
        if tray.get('icon'):
            shell.setTrayIcon(_pulseIcon(tray['icon']))
        for action in tray.get('actions', []):
            shell.addTrayAction(action.get('text', ''), None,
                                bool(action.get('checkable', False)),
                                bool(action.get('separator', False)),
                                action.get('command', ''))
        if tray.get('show_main', True) is False:
            shell.hideWindow()
    if spec.get('main') and hasattr(shell, 'setMainWidget'):
        shell.setMainWidget(_pageBody(spec['main'], shell, margins=0))

    size = spec.get('size')
    if size:
        shell.resize(int(size[0]), int(size[1]))
    return shell


def build(spec: dict, parent=None):
    """按蓝图建窗口，返回对应壳的实例。"""
    if spec.get('theme'):
        setTheme(Theme.DARK if spec['theme'] == 'dark' else Theme.LIGHT)

    title = spec.get('title', '')
    subtitle = spec.get('subtitle', '')
    footer = spec.get('footer', {})
    state = _state(spec['state']) if isinstance(spec.get('state'), str) else LampState.OFF
    kind = spec.get('shell', 'host')

    if kind == 'host':
        shell = HostShell(title, subtitle, parent, mica=bool(spec.get('mica', False)),
                          footer=footer, state=state)
    elif kind == 'panel':
        shell = PanelShell(title, subtitle, parent, footer=footer, state=state, margins=12)
        if spec.get('layout'):
            shell.setBody(_pageBody(spec['layout'], shell, margins=0))
    elif kind == 'menu':
        shell = MenuShell(title, subtitle, parent, footer=footer, state=state)
    elif kind == 'toolbar':
        shell = ToolBarShell(title, subtitle, parent, footer=footer, state=state,
                             iconSize=int(spec.get('icon_size', 18)))
    elif kind == 'dock':
        shell = DockShell(title, subtitle, parent, footer=footer, state=state)
    elif kind == 'studio':
        shell = StudioShell(title, subtitle, parent, footer=footer, state=state,
                            toolWidth=int(spec.get('tool_width', 46)),
                            panelWidth=int(spec.get('panel_width', 280)))
    elif kind == 'tray':
        shell = TrayShell(title, subtitle, parent, footer=footer, state=state,
                          tooltip=spec.get('tray', {}).get('tooltip', ''),
                          quitOnClose=bool(spec.get('tray', {}).get('quit_on_close', False)))
    else:
        raise ValueError('unknown shell: %r' % kind)

    return populate(shell, spec)


# ---------------------------------------------------------------- 导出 Python


def _pyArg(key, value):
    """把一个属性值写成 Python 表达式。"""
    if key == 'state' and isinstance(value, LampState):
        return 'LampState.%s' % value.name
    if key == 'icon' and getattr(value, 'name', None):
        return 'PulseIcon.%s' % value.name
    return repr(value)


class _Py:
    """带缩进与变量去重的小代码缓冲。"""

    def __init__(self):
        self.lines = []
        self._counts = {}

    def add(self, level: int, text: str = ''):
        self.lines.append('    ' * level + text if text else '')

    def unique(self, base: str) -> str:
        count = self._counts.get(base, 0) + 1
        self._counts[base] = count
        return base if count == 1 else '%s%d' % (base, count)


def _emitWidget(item: dict, level: int, py: _Py) -> str:
    name = item['widget']
    cls = WIDGETS.get(name)
    if cls is None:
        raise ValueError('unknown widget: %r' % name)

    kwargs, pending = splitProps(cls, item)
    argText = ', '.join('%s=%s' % (k, _pyArg(k, v)) for k, v in kwargs.items())
    var = py.unique('w_%s' % (item.get('name') or name.lower()))
    py.add(level, '%s = %s(%s)' % (var, name, argText))

    for key, value in pending.items():
        if key == 'icon':
            py.add(level, '%s.setIcon(%s)' % (var, _pyArg('icon', value)))
        else:
            py.add(level, '%s.set%s(%s)' % (var, key[:1].upper() + key[1:], _pyArg(key, value)))
    for value in item.get('series', []):
        py.add(level, '%s.append(%r)' % (var, value))
    for call in item.get('calls', []):
        args = ', '.join(repr(a) for a in call[1]) if len(call) > 1 else ''
        py.add(level, '%s.%s(%s)' % (var, call[0], args))
    if item.get('name'):
        py.add(level, '%s.setObjectName(%r)' % (var, item['name']))
    if item.get('tooltip'):
        py.add(level, '%s.setToolTip(%r)' % (var, item['tooltip']))
    for key, setter in _SIZES:
        if item.get(key):
            py.add(level, '%s.%s(%d)' % (var, setter, int(item[key])))
    return var


def _emitCard(spec: dict, level: int, py: _Py) -> str:
    var = py.unique('card_%s' % (spec.get('name') or 'box'))
    py.add(level, '%s = SimpleCardWidget()' % var)
    py.add(level, '%s.setBorderRadius(%d)' % (var, int(spec.get('radius', 10))))
    py.add(level, '%s_lay = QVBoxLayout(%s)' % (var, var))
    margin = int(spec.get('margin', 16))
    py.add(level, '%s_lay.setContentsMargins(%d, %d, %d, %d)'
           % (var, margin, margin, margin, margin))
    py.add(level, '%s_lay.setSpacing(%d)' % (var, int(spec.get('spacing', 10))))
    if spec.get('title'):
        py.add(level, '%s_head = QHBoxLayout()' % var)
        py.add(level, '%s_title = StrongBodyLabel(%r)' % (var, spec['title']))
        py.add(level, '%s_title.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)' % var)
        py.add(level, '%s_head.addWidget(%s_title)' % (var, var))
        if spec.get('subtitle'):
            py.add(level, '%s_sub = CaptionLabel(%r)' % (var, spec['subtitle']))
            py.add(level, '%s_sub.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)' % var)
            py.add(level, '%s_head.addWidget(%s_sub)' % (var, var))
        py.add(level, '%s_head.addStretch(1)' % var)
        py.add(level, '%s_lay.addLayout(%s_head)' % (var, var))
    if spec.get('layout'):
        fill = bool(spec.get('fill', False))
        _emitLayout(spec['layout'], '%s_body' % var, level, py, owner=None,
                    attach='%s_lay' % var, stretch=1 if fill else 0, margins=(0, 0, 0, 0))
        if not fill:
            py.add(level, '%s_lay.addStretch(1)' % var)
    if spec.get('name'):
        py.add(level, '%s.setObjectName(%r)' % (var, spec['name']))
    return var


def _emitLayout(spec: dict, var: str, level: int, py: _Py, owner=None, attach=None,
                stretch: int = 0, margins=None):
    if spec.get('type') == 'absolute':
        py.add(level, '%s = QWidget()' % var)
        py.add(level, '%s.setMinimumSize(%d, %d)'
               % (var, int(spec.get('width', 0)), int(spec.get('height', 0))))
        if attach:
            py.add(level, '%s.addWidget(%s, %d)' % (attach, var, stretch))
        for item in spec.get('items', []):
            wvar = _emitCard(item['card'], level, py) if 'card' in item \
                else _emitWidget(item, level, py)
            py.add(level, '%s.setParent(%s)' % (wvar, var))
            py.add(level, '%s.setGeometry(%d, %d, %d, %d)' % (
                wvar, int(item.get('x', 0)), int(item.get('y', 0)),
                int(item.get('width', 160)), int(item.get('height', 80))))
            py.add(level, '%s.show()' % wvar)
        return

    kind = spec.get('type', 'column')
    clsName = {'row': 'QHBoxLayout', 'grid': 'QGridLayout', 'column': 'QVBoxLayout'}[kind]
    py.add(level, '%s = %s(%s)' % (var, clsName, owner or ''))
    box = margins or spec.get('margins', (0, 0, 0, 0))
    py.add(level, '%s.setContentsMargins(%s)' % (var, ', '.join(str(int(v)) for v in box)))
    py.add(level, '%s.setSpacing(%d)' % (var, int(spec.get('spacing', 8))))
    if attach:
        py.add(level, '%s.addLayout(%s, %d)' % (attach, var, stretch))

    columns = max(1, int(spec.get('columns', 2)))
    index = 0
    for i, item in enumerate(spec.get('items', [])):
        kind = item.get('type')
        if kind == 'stretch' and 'card' not in item and 'widget' not in item:
            if clsName == 'QGridLayout':
                py.add(level, '%s.setRowStretch(%d, 1)' % (var, index))
            else:
                py.add(level, '%s.addStretch(1)' % var)
            continue
        if kind and 'card' not in item and 'widget' not in item:
            nestedVar = '%s_sub%d' % (var, i)
            _emitLayout(item, nestedVar, level, py)
            if clsName == 'QGridLayout':
                py.add(level, '%s.addLayout(%s, %d, %d)' % (
                    var, nestedVar, index // columns, index % columns))
                index += 1
            else:
                py.add(level, '%s.addLayout(%s, %d)' % (var, nestedVar, int(item.get('stretch', 0))))
            continue

        if 'card' in item:
            widgetVar = _emitCard(item['card'], level, py)
            item = item['card']
        else:
            widgetVar = _emitWidget(item, level, py)

        if clsName == 'QGridLayout':
            py.add(level, '%s.addWidget(%s, %d, %d, %d, %d)' % (
                var, widgetVar, index // columns, index % columns,
                int(item.get('row_span', 1)), int(item.get('column_span', 1))))
        else:
            align = item.get('align')
            if align and align in _ALIGN:
                py.add(level, '%s.addWidget(%s, %d, %s)' % (
                    var, widgetVar, int(item.get('stretch', 0)), _ALIGN[align]))
            else:
                py.add(level, '%s.addWidget(%s, %d)' % (
                    var, widgetVar, int(item.get('stretch', 0))))
        index += 1


def _usedWidgets(spec: dict) -> set:
    """扫一遍蓝图，收集引用到的控件类名（决定 import 清单）。"""
    used = set()

    def walk(layout):
        for item in layout.get('items', []):
            if 'card' in item:
                used.add('SimpleCardWidget')
                if item['card'].get('title'):
                    used.add('StrongBodyLabel')
                if item['card'].get('subtitle'):
                    used.add('CaptionLabel')
                if item['card'].get('layout'):
                    walk(item['card']['layout'])
            elif item.get('type') and 'widget' not in item:
                walk(item)
            elif item.get('widget'):
                used.add(item['widget'])

    layouts = []
    if spec.get('layout'):
        layouts.append(spec['layout'])
    for page in spec.get('pages', []):
        layouts.append(page.get('layout', {}))
    for dock in spec.get('docks', []):
        layouts.append(dock.get('layout', {}))
    for panel in spec.get('panels', []):
        layouts.append(panel.get('layout', {}))
    for key in ('options_bar', 'canvas', 'main'):
        if spec.get(key):
            layouts.append(spec[key])
    for layout in layouts:
        walk(layout)
    return used


_SHELL_CLASS = {
    'host': 'HostShell',
    'panel': 'PanelShell',
    'menu': 'MenuShell',
    'toolbar': 'ToolBarShell',
    'dock': 'DockShell',
    'studio': 'StudioShell',
    'tray': 'TrayShell',
}


def _handlers(spec: dict) -> list:
    """导出代码里要留空的槽：命令按钮、菜单动作、工具箱、托盘动作。"""
    items = []
    for i, command in enumerate(spec.get('commands', [])):
        items.append((command.get('command', 'cmd%d' % i), command.get('text', '')))
    for menu in spec.get('menus', []):
        for action in menu.get('actions', []):
            if action.get('command'):
                items.append((action['command'], action.get('text', '')))
    for tool in spec.get('tools', []):
        if tool.get('command'):
            items.append((tool['command'], tool.get('tooltip', '')))
    for tool in spec.get('toolbar', []):
        if tool.get('command'):
            items.append((tool['command'], tool.get('tooltip', '')))
    for action in spec.get('tray', {}).get('actions', []):
        if action.get('command'):
            items.append((action['command'], action.get('text', '')))
    return items


def exportPython(spec: dict) -> str:
    """把蓝图翻成可直接运行的 Python 源码。"""
    kind = spec.get('shell', 'host')
    shellName = _SHELL_CLASS.get(kind)
    if shellName is None:
        raise ValueError('unknown shell: %r' % kind)
    used = _usedWidgets(spec) | {shellName, 'PulseIcon', 'LampState'}
    names = sorted(used)

    py = _Py()
    py.add(0, '# coding: utf-8')
    py.add(0, '"""上位机界面 —— 由 Pulse-Widgets 蓝图导出，业务逻辑往下补即可。"""')
    py.add(0, 'import sys')
    py.add(0)
    py.add(0, 'from PyQt5.QtCore import Qt')
    py.add(0, 'from PyQt5.QtWidgets import (QApplication, QGridLayout, QHBoxLayout, QSizePolicy,')
    py.add(0, '                             QVBoxLayout, QWidget)')
    if names:
        first = 'from pulseui import (%s' % names[0]
        py.add(0, first + (',' if len(names) > 1 else ')'))
        rest = names[1:]
        for i, name in enumerate(rest):
            tail = ')' if i == len(rest) - 1 else ','
            py.add(0, '                     %s%s' % (name, tail))
    py.add(0)
    py.add(0)

    def holder(var, layout, margins=8):
        """生成一个带布局的 QWidget 容器（dock / canvas / panel / tray 主窗都用它）。"""
        py.add(2, '%s = QWidget()' % var)
        py.add(2, '%s_lay = QVBoxLayout(%s)' % (var, var))
        py.add(2, '%s_lay.setContentsMargins(%d, %d, %d, %d)'
               % (var, margins, margins, margins, margins))
        _emitLayout(layout or {'type': 'column'}, '%s_sub' % var, 2, py,
                    attach='%s_lay' % var, stretch=1)
        return var

    title = spec.get('title', '')
    subtitle = spec.get('subtitle', '')
    py.add(0, 'class MainWindow(%s):' % shellName)
    py.add(1, 'def __init__(self, parent=None):')
    py.add(2, 'super().__init__(%r, %r, parent)' % (title, subtitle))
    py.add(2, 'self.setWindowTitle(%r)' % title)
    size = spec.get('size') or [1200, 760]
    py.add(2, 'self.resize(%d, %d)' % (int(size[0]), int(size[1])))
    footer = spec.get('footer', {})
    if footer.get('left'):
        py.add(2, 'self.setStatus(%r)' % footer['left'])
    if footer.get('right'):
        py.add(2, 'self.setFooterRight(%r)' % footer['right'])
    py.add(2)

    for i, command in enumerate(spec.get('commands', [])):
        icon = ', icon=PulseIcon.%s' % command['icon'] if command.get('icon') else ''
        primary = 'True' if command.get('primary') else 'False'
        handler = 'on%s' % command.get('command', 'cmd%d' % i).capitalize()
        py.add(2, 'self.%s = self.addCommand(%r, self.%s, primary=%s%s)' % (
            command.get('command', 'btn%d' % i), command.get('text', ''), handler, primary, icon))
    if spec.get('commands'):
        py.add(2)

    # 菜单（menu 壳）
    for i, menu in enumerate(spec.get('menus', [])):
        var = 'menu_%d' % i
        py.add(2, 'self.%s = self.addMenu(%r)' % (var, menu.get('title', '')))
        for action in menu.get('actions', []):
            if action.get('separator') or action.get('text') == '-':
                py.add(2, 'self.addMenuAction(self.%s, "+", separator=True)' % var)
                continue
            slot = 'self.on%s' % action['command'].capitalize() if action.get('command') else 'None'
            args = ['self.%s' % var, repr(action.get('text', ''))]
            if slot != 'None' or action.get('shortcut'):
                args.append(slot)
            if action.get('shortcut'):
                args.append(repr(action['shortcut']))
            elif action.get('checkable'):
                args.append("''")
            if action.get('checkable'):
                args.append('checkable=True')
            py.add(2, 'self.addMenuAction(%s)' % ', '.join(args))
        py.add(2)

    # panel 壳的顶层内容
    if kind == 'panel' and spec.get('layout'):
        py.add(2, 'body = QWidget()')
        py.add(2, 'body_lay = QVBoxLayout(body)')
        py.add(2, 'body_lay.setContentsMargins(12, 12, 12, 12)')
        _emitLayout(spec['layout'], 'body_sub', 2, py, attach='body_lay', stretch=1)
        py.add(2, 'self.setBody(body)')
        py.add(2)

    # 中央页面（host / menu / dock）
    if kind in ('host', 'menu', 'toolbar', 'dock'):
        for i, page in enumerate(spec.get('pages', [])):
            route = page.get('route', 'page%d' % i)
            py.add(2, '# 页面：%s' % (page.get('title') or route))
            py.add(2, 'page_%s = QWidget()' % route)
            py.add(2, 'page_%s_lay = QVBoxLayout(page_%s)' % (route, route))
            py.add(2, 'page_%s_lay.setContentsMargins(12, 12, 12, 12)' % route)
            _emitLayout(page.get('layout', {'type': 'column'}), 'page_%s_sub' % route, 2, py,
                        attach='page_%s_lay' % route, stretch=1)
            py.add(2, 'self.addPage(%r, page_%s, %r, %r)' % (
                route, route, page.get('title', ''), page.get('icon', 'HOME')))
            py.add(2)

    # 停靠面板（dock 壳）
    for i, dock in enumerate(spec.get('docks', [])):
        var = holder('dock_%d' % i, dock.get('layout'))
        py.add(2, 'self.addDock(%r, %r, %s, size=%r, name=%r)' % (
            dock.get('area', 'right'), dock.get('title', ''), var,
            dock.get('size'), dock.get('name', '')))
        py.add(2)

    # 工具栏动作（toolbar 壳）
    for tool in spec.get('toolbar', []):
        if tool.get('separator') or tool.get('text') == '-':
            py.add(2, 'self.addSeparator()')
            continue
        slot = 'self.on%s' % tool['command'].capitalize() if tool.get('command') else 'None'
        py.add(2, 'self.addTool(PulseIcon.%s, %s, %r, checkable=%r)' % (
            (tool.get('icon') or 'HOME'), slot, tool.get('tooltip', ''),
            bool(tool.get('checkable', False))))
    if spec.get('toolbar'):
        py.add(2)

    # 工具箱 / 选项条 / 画布 / 右侧面板（studio 壳）
    for tool in spec.get('tools', []) if kind == 'studio' else []:
        slot = 'self.on%s' % tool['command'].capitalize() if tool.get('command') else 'None'
        py.add(2, 'self.addTool(PulseIcon.%s, %s, %r, checkable=%r)' % (
            (tool.get('icon') or 'HOME'), slot, tool.get('tooltip', ''),
            bool(tool.get('checkable', False))))
    if spec.get('options_bar'):
        var = holder('options', spec['options_bar'])
        if kind == 'toolbar':
            py.add(2, 'self.addToolBarWidget(%s, pushRight=True)' % var)
        else:
            py.add(2, 'self.setOptionsBar(%s)' % var)
    if kind == 'studio':
        var = holder('canvas', spec.get('canvas'))
        py.add(2, 'self.setCanvas(%s)' % var)
    for i, panel in enumerate(spec.get('panels', [])):
        var = holder('panel_%d' % i, panel.get('layout'))
        py.add(2, 'self.addPanel(%r, %s, size=%r, name=%r)' % (
            panel.get('title', ''), var, panel.get('size'), panel.get('name', '')))
    if spec.get('tools') or spec.get('panels') or spec.get('options_bar'):
        py.add(2)

    # 托盘壳：托盘图标 / 动作 / 主窗
    tray = spec.get('tray', {})
    if tray:
        if tray.get('icon'):
            py.add(2, 'self.setTrayIcon(PulseIcon.%s)' % tray['icon'])
        if tray.get('tooltip'):
            py.add(2, 'self.setToolTip(%r)' % tray['tooltip'])
        for action in tray.get('actions', []):
            if action.get('separator') or action.get('text') == '-':
                py.add(2, 'self.addTrayAction("+", separator=True)')
                continue
            slot = 'self.on%s' % action['command'].capitalize() if action.get('command') else 'None'
            py.add(2, 'self.addTrayAction(%r, %s, checkable=%r)' % (
                action.get('text', ''), slot, bool(action.get('checkable', False))))
    if spec.get('main'):
        var = holder('main_body', spec['main'])
        py.add(2, 'self.setMainWidget(%s)' % var)
    if tray or spec.get('main'):
        py.add(2)

    py.add(2, '# 业务逻辑就从这里接')
    for command_id, label in _handlers(spec):
        py.add(1, '')
        py.add(1, 'def on%s(self):' % command_id.capitalize())
        py.add(2, '"""TODO: 接上「%s」的动作。"""' % label)
        py.add(2, 'self.setStatus(%r)' % ('%s → 待实现' % label))
    py.add(1, '')

    py.add(0)
    py.add(0)
    py.add(0, 'if __name__ == "__main__":')
    py.add(1, 'app = QApplication(sys.argv)')
    py.add(1, 'window = MainWindow()')
    py.add(1, 'window.show()')
    py.add(1, 'sys.exit(app.exec_())')
    return '\n'.join(py.lines) + '\n'


EXAMPLE = {
    'version': 1,
    'shell': 'host',
    'title': '声学检测上位机',
    'subtitle': '线体 A · 三工位',
    'size': [1200, 760],
    'footer': {'left': '就绪', 'right': 'v0.1', 'clock': True},
    'commands': [
        {'text': '开始采集', 'primary': True, 'icon': 'PLAY', 'command': 'start'},
        {'text': '停止', 'command': 'stop'},
    ],
    'pages': [
        {
            'route': 'overview',
            'title': '总览',
            'icon': 'HOME',
            'layout': {
                'type': 'grid',
                'columns': 2,
                'items': [
                    {
                        'card': {
                            'title': '产线状态',
                            'subtitle': '3 台在线',
                            'layout': {
                                'type': 'row',
                                'items': [
                                    {'widget': 'StatusLamp', 'name': 'lamp_a', 'text': '主轴',
                                     'state': 'run'},
                                    {'widget': 'BarMeter', 'name': 'load', 'text': '设备负载',
                                     'maximum': 100, 'unit': '%', 'value': 62},
                                ],
                            },
                        },
                    },
                    {
                        'card': {
                            'title': '主轴转速',
                            'fill': True,
                            'layout': {
                                'type': 'row',
                                'items': [
                                    {'widget': 'DialGauge', 'name': 'speed', 'title': '主轴',
                                     'maximum': 12000, 'unit': 'rpm', 'value': 8600},
                                ],
                            },
                        },
                    },
                ],
            },
        },
    ],
}







