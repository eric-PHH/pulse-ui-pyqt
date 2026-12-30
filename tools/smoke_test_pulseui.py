# coding: utf-8
"""对 pulseui 做冒烟测试：导入、实例化、显示、截图级刷新，全在 offscreen 下跑。"""
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout

app = QApplication(sys.argv)

import pulseui as ui

CASES = [
    ('PushButton', lambda: ui.PushButton('确定')),
    ('PrimaryPushButton', lambda: ui.PrimaryPushButton('主要')),
    ('TransparentToolButton', lambda: ui.TransparentToolButton(ui.PulseIcon.ADD)),
    ('PillPushButton', lambda: ui.PillPushButton('Pill')),
    ('CheckBox', lambda: ui.CheckBox('勾选')),
    ('SwitchButton', lambda: ui.SwitchButton()),
    ('ComboBox', lambda: ui.ComboBox()),
    ('LineEdit', lambda: ui.LineEdit()),
    ('SearchLineEdit', lambda: ui.SearchLineEdit()),
    ('Slider', lambda: ui.Slider()),
    ('SpinBox', lambda: ui.SpinBox()),
    ('ProgressBar', lambda: ui.ProgressBar()),
    ('ProgressRing', lambda: ui.ProgressRing()),
    ('BodyLabel', lambda: ui.BodyLabel('正文')),
    ('TitleLabel', lambda: ui.TitleLabel('标题')),
    ('InfoBadge', lambda: ui.InfoBadge.info(3)),
    ('CardWidget', lambda: ui.CardWidget()),
    ('HeaderCardWidget', lambda: ui.HeaderCardWidget()),
    ('ScrollArea', lambda: ui.SmoothScrollArea()),
    ('ListWidget', lambda: ui.ListWidget()),
    ('TreeWidget', lambda: ui.TreeWidget()),
    ('TableWidget', lambda: ui.TableWidget(parent=None)),
    ('TabWidget', lambda: ui.TabWidget()),
    ('Pivot', lambda: ui.Pivot()),
    ('SegmentedWidget', lambda: ui.SegmentedWidget()),
    ('CommandBar', lambda: ui.CommandBar()),
    ('PipsPager', lambda: ui.PipsPager()),
    ('SpinBox', lambda: ui.SpinBox()),
    ('CalendarPicker', lambda: ui.CalendarPicker()),
    ('TimePicker', lambda: ui.TimePicker()),
    ('SettingCard', lambda: ui.SettingCard(ui.PulseIcon.SETTING, '设置', '说明')),
    ('SwitchSettingCard', lambda: ui.SwitchSettingCard(ui.PulseIcon.SETTING, '开关')),
    ('SettingCardGroup', lambda: ui.SettingCardGroup('组')),
    ('ExpandGroupSettingCard', lambda: ui.ExpandGroupSettingCard(ui.PulseIcon.SETTING, '组', '说明')),
    ('ToolTipFilter', lambda: QWidget()),
    ('RoundMenu', lambda: ui.RoundMenu()),
    ('FlowLayout', lambda: ui.FlowLayout()),
    ('VBoxLayout', lambda: ui.VBoxLayout(QWidget())),
    ('SplashScreen', lambda: ui.SplashScreen(ui.PulseIcon.IOT)),
    ('PulseWindow', lambda: ui.PulseWindow()),
    ('AcrylicWindow', lambda: ui.window.frameless.AcrylicWindow()),
    ('MediaPlayer', lambda: ui.MediaPlayer()),
    ('TeachingTip', lambda: ui.TeachingTipView('标题', '正文', ui.PulseIcon.INFO, None, True, ui.TeachingTipTailPosition.BOTTOM)),
]

# 工业控件：paintEvent 里抛异常会被 PyQt5 直接 abort（无 traceback），
# 光靠 import / 实例化发现不了，所以下面每个都要真渲染一次。
INDUSTRIAL = [
    ('StatusLamp', lambda: ui.StatusLamp('主轴', ui.LampState.RUN), (120, 30)),
    ('SignalTower', lambda: ui.SignalTower(red=True, green=True), (40, 150)),
    ('DialGauge', lambda: ui.DialGauge('扭矩', unit='N·m', minimum=0, maximum=120), (180, 190)),
    ('TankGauge', lambda: ui.TankGauge('料位', minimum=0, maximum=500, unit='kg'), (100, 210)),
    ('BarMeter', lambda: ui.BarMeter('负载', minimum=0, maximum=100, unit='%'), (260, 30)),
    ('TrendChart', lambda: ui.TrendChart(channels=['A', 'B']), (420, 200)),
    ('LevelMeter', lambda: ui.LevelMeter('MIC 1', -60, 0, 'dB', channels=2), (200, 190)),
    ('SpectrumBars', lambda: ui.SpectrumBars(), (280, 190)),
    ('VerdictPanel', lambda: ui.VerdictPanel('外观检测'), (220, 140)),
    ('CycleTimer', lambda: ui.CycleTimer('单件节拍', target=12.0), (220, 110)),
    ('AlarmBar ERROR', lambda: ui.AlarmBar('error', 'CH2 气隙超差 · 连续 3 件', time='12:04:11',
                                           count=3), (620, 44)),
    ('AlarmBar OK', lambda: _alarmOk(), (620, 36)),
    ('CTHistogram', lambda: _ctHistogram(), (440, 168)),
    ('CTHistogram EMPTY', lambda: ui.CTHistogram(unit='s', target=2.0), (440, 168)),
    ('PulseRing', lambda: ui.PulseRing(62, 0, 100, unit='%', text='采集进度'), (150, 150)),
    ('PulseBeacon', lambda: ui.PulseBeacon('采集站 01', 'run'), (170, 44)),
    ('PulseTrain', lambda: ui.PulseTrain(period=0.4, duty=0.35), (320, 96)),
    ('PulseMark', lambda: ui.PulseMark('pulse', size=22, tagline='Pulse Widgets'), (260, 70)),
    ('WaveScope SIN', lambda: ui.WaveScope(kind='sin', frequency=3.0), (240, 130)),
    ('WaveScope PULSE', lambda: ui.WaveScope(kind='pulse', frequency=2.0, duty=0.12), (240, 130)),
    ('WaveScope ECG', lambda: ui.WaveScope(kind='ecg', frequency=1.2), (240, 130)),
    ('WaveScope NOISE', lambda: ui.WaveScope(kind='noise', frequency=8.0), (240, 130)),
    ('WaveScope DUAL', lambda: _dualScope(), (360, 170)),
    ('WaveScope QUAD', lambda: _quadScope(), (360, 170)),
    ('WaveScope TRIG', lambda: _triggerScope(), (360, 200)),
    ('HostShell', lambda: _hostShell(), (520, 360)),
    ('PanelShell', lambda: _panelShell(), (460, 320)),
    ('MenuShell', lambda: _menuShell(), (560, 380)),
    ('ToolBarShell', lambda: _toolBarShell(), (560, 360)),
    ('DockShell', lambda: _dockShell(), (600, 400)),
    ('StudioShell', lambda: _studioShell(), (640, 400)),
    ('TrayShell', lambda: _trayShell(), (420, 320)),
    ('Blueprint HOST', lambda: _blueprintHost(), (520, 380)),
    ('Blueprint EXPORT', lambda: _blueprintExport(), (220, 30)),
]


def _menuShell():
    shell = ui.MenuShell('菜单栏上位机', '线体 B', footer={'left': '就绪', 'clock': True})
    shell.addMenu('文件')
    shell.addMenuAction('文件', '退出', None)
    shell.addPage('main', QWidget(), '主界面', 'HOME')
    assert shell.pages() == ['main'] and '文件' in shell.menus()
    shell.goto('main')
    return shell


def _toolBarShell():
    shell = ui.ToolBarShell('工具栏上位机', '工位 1', footer={'left': '就绪'})
    action = shell.addTool(ui.PulseIcon.PLAY, None, '开始')
    shell.addSeparator()
    shell.addToolBarWidget(ui.CaptionLabel('CH1'))
    shell.addPage('main', QWidget(), '主界面', 'HOME')
    assert action is not None and len(shell.toolActions()) >= 1
    assert len(shell.toolWidgets()) >= 1
    return shell


def _dockShell():
    shell = ui.DockShell('停靠工作台', '线体 C', footer={'left': '就绪', 'clock': True})
    shell.addPage('scope', QWidget(), '示波器')
    shell.addDock('right', '通道参数', ui.BarMeter('增益', 0, 60, 'dB'), size=220)
    shell.addDock('bottom', '运行日志', ui.CaptionLabel('12:00 启动'), size=90)
    assert len(shell.docks()) == 2
    shell.toggleDock('通道参数')
    shell.toggleDock('通道参数')
    return shell


def _studioShell():
    shell = ui.StudioShell('标注台', '工位 2', footer={'left': '就绪'})
    shell.addTool(ui.PulseIcon.SEARCH, None, '选择', checkable=True)
    shell.addTool(ui.PulseIcon.SAVE, None, '导出')
    shell.setOptionsBar(ui.BarMeter('幅值', 0, 100, '%'))
    shell.setCanvas(ui.WaveScope(kind='pulse', duty=0.2))
    shell.addPanel('属性', ui.BarMeter('脉宽', 0, 100, '%'), size=200)
    assert len(shell.tools()) == 2 and shell.canvasWidget() is not None
    assert '属性' in shell.panels()
    shell.setActiveTool(0)
    return shell


def _trayShell():
    shell = ui.TrayShell('采集助手', '常驻托盘', footer={'left': '常驻'},
                         tooltip='声学采集', quitOnClose=False)
    shell.setMainWidget(ui.StatusLamp('采集服务', ui.LampState.RUN))
    shell.addTrayAction('开始采集', None)
    shell.addTrayAction('-', None, separator=True)
    assert shell.mainWidget() is not None and len(shell.trayActions()) >= 2
    return shell


def _hostShell():
    host = ui.HostShell('测试上位机', '线体 A', footer={'left': '就绪', 'clock': True})
    host.addCommand('开始采集', primary=True, icon=ui.PulseIcon.PLAY)
    host.addCommand('停止')
    host.addPage('overview', QWidget(), '总览', 'HOME')
    host.addPage('params', QWidget(), '参数', 'SETTING')
    host.setState('run', '运行')
    host.setStatus('采集就绪')
    assert host.pages() == ['overview', 'params']
    assert host.status() == '采集就绪'
    assert len(host.commands()) == 2
    host.goto('params')
    return host


def _panelShell():
    panel = ui.PanelShell('检测工位 2', '声学')
    card = ui.SimpleCardWidget()
    bodyLayout = QVBoxLayout(card)
    bodyLayout.addWidget(ui.BarMeter('主轴负载', 0, 100, '%'))
    panel.setBody(card)
    panel.setStatus('待料')
    assert panel.body() is card
    assert panel.status() == '待料'
    return panel


def _blueprintHost():
    win = ui.buildFromBlueprint(ui.BLUEPRINT_EXAMPLE)
    assert win.widget('load') is not None
    assert win.widget('speed') is not None
    spec = ui.blueprintSchema()
    assert 'WaveScope' in spec['widgets'] and len(spec['widgets']) >= 30
    return win


def _blueprintExport():
    source = ui.exportBlueprintPython(ui.BLUEPRINT_EXAMPLE)
    assert 'class MainWindow' in source and 'buildFromBlueprint' not in source
    compile(source, 'blueprint_export', 'exec')
    return ui.CaptionLabel('导出 %d 行可运行代码' % len(source.splitlines()))


def _triggerScope():
    scope = ui.WaveScope(kind='sin', frequency=2.0, timeBase=0.01, triggerLevel=0.45)
    assert scope.triggerLevel() == 0.45
    assert scope.timeBaseText() == '10 ms/格'
    scope.setTriggerEdge('fall')
    assert scope.triggerEdge() == 'fall'
    scope.setTimeBase(0.002)
    assert scope.timeBaseText() == '2 ms/格'
    scope.setTimeBase(0.2)
    assert scope.timeBaseText() == '0.20 s/格'
    scope.setRunning(False)
    assert scope.isRunning() is False
    scope.single()
    scope.setRunning(True)
    return scope


def _alarmOk():
    bar = ui.AlarmBar('ok', '自上次同步 12 分钟 · 0 条待传', time='12:05:38', compact=True)
    bar.setLevel('warning')
    assert bar.level() == 'warning'
    bar.setAlarm('warning', '气隙偏大趋势', count=4)
    assert bar.count() == 4
    return bar


def _ctHistogram():
    hist = ui.CTHistogram(unit='s', target=2.0, bins=12)
    hist.setSamples([1.92, 1.88, 2.05, 1.97, 2.31, 1.92, 1.99, 2.12, 1.86, 1.94])
    assert len(hist.samples()) == 10
    assert 1.9 < hist.mean() < 2.0
    assert hist.p95() >= hist.mean()
    hist.addSample(1.95)
    assert len(hist.samples()) == 11
    return hist


def _dualScope():
    scope = ui.WaveScope(kind='sin', frequency=2.5, channels=2)
    scope.setChannel(1, kind='pulse', frequency=2.5, duty=0.10, amplitude=0.75)
    assert scope.channels() == 2
    assert scope.measure(1)[0] == 1.5      # Vpp
    assert scope.scaleText().startswith('2 CH')
    return scope


def _quadScope():
    scope = ui.WaveScope(kind='sin', frequency=3.0, channels=4)
    scope.setChannel(1, kind='square', frequency=3.0, duty=0.5, amplitude=0.70)
    scope.setChannel(2, kind='tri', frequency=3.0, amplitude=0.45)
    scope.setChannel(3, kind='pulse', frequency=3.0, duty=0.12, amplitude=0.85)
    assert scope.channels() == 4
    assert scope.measure(3)[1] < scope.measure(3)[0]   # RMS 小于 Vpp
    return scope

win = QWidget()
layout = QVBoxLayout(win)
ok, fail = [], []
for name, factory in CASES:
    try:
        w = factory()
        if isinstance(w, QWidget):
            layout.addWidget(w)
        ok.append(name)
    except Exception as e:
        fail.append((name, '%s: %s' % (type(e).__name__, e)))
        traceback.print_exc()

win.resize(600, 900)
win.show()
app.processEvents()

# 工业控件：逐个人工渲染，触发一次完整 paintEvent
from PyQt5.QtGui import QPixmap
from pulseui import Theme, setTheme

industrial_ok, industrial_fail = [], []
for theme in (Theme.LIGHT, Theme.DARK):
    setTheme(theme)
    for name, factory, size in INDUSTRIAL:
        try:
            w = factory()
            w.resize(*size)
            pix = QPixmap(w.size())
            w.render(pix)
            industrial_ok.append('%s/%s' % (name, theme))
        except Exception as e:      # 一般走不到，paintEvent 异常会直接 abort
            industrial_fail.append((name, theme, '%s: %s' % (type(e).__name__, e)))
setTheme(Theme.LIGHT)

print('通过 %d / %d' % (len(ok), len(CASES)))
print('工业控件渲染 %d / %d' % (len(industrial_ok), len(INDUSTRIAL) * 2))
if fail:
    print('失败:')
    for n, e in fail:
        print('  -', n, '->', e)
if industrial_fail:
    print('工业控件失败:')
    for n, t, e in industrial_fail:
        print('  -', n, t, '->', e)
if fail or industrial_fail:
    sys.exit(1)
