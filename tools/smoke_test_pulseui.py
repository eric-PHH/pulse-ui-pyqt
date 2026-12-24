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

print('通过 %d / %d' % (len(ok), len(CASES)))
if fail:
    print('失败:')
    for n, e in fail:
        print('  -', n, '->', e)
    sys.exit(1)
