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
from ..widgets.basic.combo_box import ComboBox
from ..widgets.basic.label import (BodyLabel, CaptionLabel, LargeTitleLabel, StrongBodyLabel,
                                   SubtitleLabel, TitleLabel)
from ..widgets.basic.line_edit import LineEdit, SearchLineEdit
from ..widgets.basic.slider import Slider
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
from ..widgets.pulse.beacon import PulseBeacon
from ..widgets.pulse.mark import PulseMark
from ..widgets.pulse.ring import PulseRing
from ..widgets.pulse.scope import WaveScope
from ..widgets.pulse.train import PulseTrain
from .shell import HostShell, PanelShell, _state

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
    'BarMeter': {'value': 'setValue，0..maximum'},
    'DialGauge': {'value': 'setValue，0..maximum'},
    'TankGauge': {'value': 'setValue，0..maximum'},
    'LevelMeter': {'value': 'setValue，dB，常用 -60..0'},
    'SpectrumBars': {'value': 'setValue，传 dB 数组'},
    'TrendChart': {'series': '点数数组，按时间顺序进通道 0'},
    'VerdictPanel': {'verdict': "ok / ng，等价于 setVerdict('ok')"},
    'CycleTimer': {'elapsed': '秒数，等价于 setElapsed'},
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
        'version': 1,
        'shells': {
            'host': '多页上位机：左侧导航 + 页头 + 页面栈 + 状态条，适合总览/工位/参数分页',
            'panel': '单页工位面板：页头 + 内容区 + 状态条，无导航，适合一工位一窗口',
        },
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
            'version': 1,
            'shell': 'host | panel',
            'title': '窗口标题',
            'subtitle': '页头副标题',
            'size': '[宽, 高]',
            'theme': 'light | dark',
            'mica': '布尔，Win11 云母背景，默认 false',
            'state': '页头状态灯：off/idle/run/ok/warning/error',
            'footer': {'left': '状态文本', 'right': '版本号', 'clock': 'true 显示时钟'},
            'commands': [{'text': '按钮文字', 'primary': True, 'icon': 'PLAY',
                          'command': 'btn_start'}],
            'pages': [{'route': 'overview', 'title': '总览', 'icon': 'HOME',
                       'layout': '<布局>'}],
            'layout': 'panel 专用：顶层内容布局',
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

        widget = _buildCard(item['card'], shell) if 'card' in item else makeWidget(item)
        if 'card' not in item and item.get('name'):
            shell.register(item['name'], widget)

        if isinstance(layout, QGridLayout):
            row, column = index // columns, index % columns
            layout.addWidget(widget, row, column,
                             int(item.get('row_span', 1)), int(item.get('column_span', 1)))
        else:
            align = _ALIGN_RUNTIME.get(item.get('align', ''))
            stretch = int(item.get('stretch', 0))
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
    """把蓝图里的命令、页面、尺寸灌进一个已建好的壳（HostShell / PanelShell）。"""
    for command in spec.get('commands', []):
        shell.addCommand(command.get('text', ''), None,
                         bool(command.get('primary', False)),
                         _pulseIcon(command['icon']) if command.get('icon') else None,
                         command.get('command', ''))

    for page in spec.get('pages', []):
        layout = page.get('layout', {'type': 'column'})
        shell.addPage(page.get('route', ''), _pageBody(layout, shell),
                      page.get('title', ''), page.get('icon', 'HOME'))

    size = spec.get('size')
    if size:
        shell.resize(int(size[0]), int(size[1]))
    return shell


def build(spec: dict, parent=None):
    """按蓝图建窗口，返回 ``HostShell`` / ``PanelShell`` 实例。"""
    if spec.get('theme'):
        setTheme(Theme.DARK if spec['theme'] == 'dark' else Theme.LIGHT)

    title = spec.get('title', '')
    subtitle = spec.get('subtitle', '')
    footer = spec.get('footer', {})
    state = _state(spec['state']) if isinstance(spec.get('state'), str) else LampState.OFF

    if spec.get('shell', 'host') == 'host':
        shell = HostShell(title, subtitle, parent, mica=bool(spec.get('mica', False)),
                          footer=footer, state=state)
    else:
        shell = PanelShell(title, subtitle, parent, footer=footer, state=state, margins=12)
        if spec.get('layout'):
            shell.setBody(_pageBody(spec['layout'], shell, margins=0))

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

    if spec.get('layout'):
        walk(spec['layout'])
    for page in spec.get('pages', []):
        walk(page.get('layout', {}))
    return used


def exportPython(spec: dict) -> str:
    """把蓝图翻成可直接运行的 Python 源码。"""
    host = spec.get('shell', 'host') == 'host'
    shellName = 'HostShell' if host else 'PanelShell'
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

    if not host and spec.get('layout'):
        py.add(2, 'body = QWidget()')
        py.add(2, 'body_lay = QVBoxLayout(body)')
        py.add(2, 'body_lay.setContentsMargins(12, 12, 12, 12)')
        _emitLayout(spec['layout'], 'body_sub', 2, py, attach='body_lay', stretch=1)
        py.add(2, 'self.setBody(body)')
        py.add(2)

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

    py.add(2, '# 业务逻辑就从这里接')
    for i, command in enumerate(spec.get('commands', [])):
        handler = 'on%s' % command.get('command', 'cmd%d' % i).capitalize()
        py.add(1, '')
        py.add(1, 'def %s(self):' % handler)
        py.add(2, '"""TODO: 接上「%s」的动作。"""' % command.get('text', ''))
        py.add(2, 'self.setStatus(%r)' % ('%s → 待实现' % command.get('text', '')))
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
