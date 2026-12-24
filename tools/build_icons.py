# coding: utf-8
"""生成 pulseui 自绘图标集（单色描边 SVG）。

视觉语言（与 Fluent 那套圆角实心图标区分开）：
  * 24x24 统一网格，2px 等宽描边，圆头线帽
  * 几何构成：斜切角、45 度箭头、方框轮廓，不使用双色与投影
  * 颜色写死在文件里（_black / _white），运行时按主题取用；
    需要自定义颜色时由 icons/icon.py 的 recolorSvg() 替换 stroke

产物：
  assets/icons/*.svg                    PulseIcon 的 174 个唯一图标 x 2 色
  assets/icons/check_box/*.svg          勾选框
  assets/icons/spin_box/*.svg           数字框上下箭头
  assets/icons/info_bar/*.svg           信息条四态（按主题取深浅色）
  assets/icons/table_view/*.svg         表格排序箭头
  assets/icons/tree_view/*.svg          树展开箭头
  assets/icons/window/close.svg         标题栏关闭按钮
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_SRC = os.path.join(ROOT, 'pulseui', 'icons', 'icon.py')
OUT = os.path.join(ROOT, 'assets', 'icons')

BLACK = '#000000'
WHITE = '#ffffff'


# ---------------------------------------------------------------- 绘图原语
def p(d, fill=False):
    if fill:
        return '<path d="%s" fill="{C}" stroke="none"/>' % d
    return '<path d="%s"/>' % d


def ln(x1, y1, x2, y2):
    return '<path d="M%s %sL%s %s"/>' % (x1, y1, x2, y2)


def pl(x1, y1, x2, y2, x3, y3):
    return '<path d="M%s %sL%s %s %s %s"/>' % (x1, y1, x2, y2, x3, y3)


def rc(x, y, w, h):
    return '<path d="M%s %sh%sv%sh-%sz"/>' % (x, y, w, h, w)


def ci(cx, cy, r, fill=True):
    d = 'M%s %sa%s %s 0 1 0 %s 0a%s %s 0 1 0 -%s 0' % (
        cx - r, cy, r, r, 2 * r, r, r, 2 * r)
    return p(d, fill)


def dots(*pts):
    return ''.join(ci(x, y, 1.2, True) for x, y in pts)


# ---------------------------------------------------------------- 图标几何
ICONS = {
    'Up': ln(12, 20, 12, 5) + pl(5, 11, 12, 4, 19, 11),
    'Down': ln(12, 4, 12, 19) + pl(5, 13, 12, 20, 19, 13),
    'LeftArrow': ln(20, 12, 4, 12) + pl(10, 6, 4, 12, 10, 18),
    'RightArrow': ln(4, 12, 20, 12) + pl(14, 6, 20, 12, 14, 18),
    'Add': ln(12, 4, 12, 20) + ln(4, 12, 20, 12),
    'Remove': ln(4, 12, 20, 12),
    'Close': ln(5, 5, 19, 19) + ln(19, 5, 5, 19),
    'AddTo': rc(4, 4, 16, 16) + ln(12, 8, 12, 16) + ln(8, 12, 16, 12),
    'RemoveFrom': rc(4, 4, 16, 16) + ln(8, 12, 16, 12),
    'More': dots((6, 12), (12, 12), (18, 12)),
    'Menu': ln(4, 7, 20, 7) + ln(4, 12, 20, 12) + ln(4, 17, 20, 17),
    'Minimize': ln(5, 17, 19, 17),
    'Accept': pl(5, 13, 10, 18, 19, 7),
    'AcceptMedium': pl(6, 12, 10, 16, 18, 7),
    'Cancel': ci(12, 12, 8, False) + ln(8.5, 8.5, 15.5, 15.5) + ln(15.5, 8.5, 8.5, 15.5),
    'CancelMedium': ln(7, 7, 17, 17) + ln(17, 7, 7, 17),
    'Completed': ci(12, 12, 8, False) + pl(8, 12, 11, 15, 16, 9),
    'Question': p('M8 9a4 4 0 1 1 5.5 3.6c-1 .4-1.5 1.2-1.5 2.4') + ci(12, 19, 1),
    'Help': ci(12, 12, 8, False) + p('M9.4 9.4a2.7 2.7 0 1 1 3.7 2.5c-.9.4-1.1 1.1-1.1 2.1') + ci(12, 17, 1),
    'Info': ci(12, 12, 8, False) + ln(12, 11, 12, 16) + ci(12, 8, 1),
    'Bus': rc(3, 4, 18, 13) + ln(3, 11, 21, 11) + ci(7, 20, 1.5) + ci(17, 20, 1.5),
    'Car': p('M3 15l2-5h14l2 5v3H3z') + ci(7.5, 18, 1.4) + ci(16.5, 18, 1.4),
    'Train': rc(5, 3, 14, 15) + ln(5, 10, 19, 10) + ci(9, 13, 1.2) + ci(15, 13, 1.2) + ln(8, 18, 6, 21) + ln(16, 18, 18, 21),
    'Airplane': p('M12 3c1 0 1.4 1.5 1.4 3v3.4l6.6 4v2l-6.6-1.8V18l2.4 1.5V21L12 20l-3.8 1.5v-1.5L10.6 18v-3.4L4 16.4v-2l6.6-4V6C10.6 4.5 11 3 12 3z'),
    'Cut': ci(7, 7, 2.2, False) + ci(7, 17, 2.2, False) + ln(9, 9, 20, 20) + ln(9, 15, 20, 4),
    'Copy': rc(4, 8, 12, 12) + p('M8 8V4h12v12h-4'),
    'Paste': rc(5, 6, 14, 16) + rc(8, 3, 8, 4) + ln(9, 12, 15, 12) + ln(9, 16, 15, 16),
    'IOT': ci(12, 12, 2.2, False) + ci(5, 5, 1.8) + ci(19, 5, 1.8) + ci(12, 20, 1.8) + ln(10.6, 10.6, 6.2, 6.2) + ln(13.4, 10.6, 17.8, 6.2) + ln(12, 14.2, 12, 18.2),
    'Pin': p('M12 21c0 0 7-6.4 7-11a7 7 0 1 0-14 0c0 4.6 7 11 7 11z') + ci(12, 10, 2.4, False),
    'Unpin': p('M12 21c0 0 7-6.4 7-11a7 7 0 1 0-14 0c0 4.6 7 11 7 11z') + ln(4, 20, 20, 4),
    'Tag': p('M4 12V4h8l8 8-8 8z') + ci(8, 8, 1.4),
    'Label': p('M6 4h12v16l-6-4-6 4z'),
    'VPN': p('M12 3l8 3v6c0 5-3.4 7.8-8 9-4.6-1.2-8-4-8-9V6z') + ci(12, 11, 2, False),
    'Cafe': p('M4 8h12v6a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4z') + p('M16 10h2a2.5 2.5 0 0 1 0 5h-2') + ln(7, 4, 7, 6) + ln(12, 4, 12, 6),
    'Chat': p('M4 5h16v11H9l-5 4z'),
    'Message': rc(3, 5, 18, 11) + pl(5, 16, 5, 20, 9, 16),
    'Feedback': p('M4 5h16v11H9l-5 4z') + ln(12, 8, 12, 12) + ci(12, 14, 0.9),
    'Code': pl(9, 7, 4, 12, 9, 17) + pl(15, 7, 20, 12, 15, 17),
    'Embed': pl(8, 7, 3, 12, 8, 17) + pl(16, 7, 21, 12, 16, 17) + ln(14, 5, 10, 19),
    'CommandPrompt': rc(3, 5, 18, 14) + pl(7, 9, 11, 12, 7, 15) + ln(13, 15, 17, 15),
    'DeveloperTools': pl(8, 8, 3, 12, 8, 16) + ln(14, 18, 20, 6) + pl(16, 8, 21, 12, 16, 16),
    'Edit': p('M4 20l1-5L16 4l4 4L9 19z') + ln(14.5, 5.5, 18.5, 9.5),
    'PencilInk': p('M12 3l5 8-5 10-5-10z') + ci(12, 11, 1.2),
    'Flag': ln(6, 21, 6, 4) + p('M6 4h12l-2.5 4L18 12H6'),
    'Font': pl(5, 20, 12, 4, 19, 20) + ln(8, 14, 16, 14),
    'FontSize': pl(3, 19, 6.5, 8, 10, 19) + ln(4, 15, 9, 15) + pl(13, 19, 17, 5, 21, 19) + ln(14.5, 14, 19.5, 14),
    'FontIncrease': pl(3, 19, 6, 9, 9, 19) + ln(4, 15, 8, 15) + ln(18, 13, 18, 5) + pl(15, 8, 18, 5, 21, 8),
    'Game': p('M7 7h10a5 5 0 0 1 4.6 7l-1 2.4a2 2 0 0 1-3.4.4L15 14H9l-2.2 2.8a2 2 0 0 1-3.4-.4l-1-2.4A5 5 0 0 1 7 7z') + ln(7.5, 9.5, 7.5, 12.5) + ln(6, 11, 9, 11) + dots((16, 10.5), (18, 12.5)),
    'Hide': p('M3 12s3.6-6 9-6 9 6 9 6-3.6 6-9 6-9-6-9-6z') + ln(4, 20, 20, 4),
    'View': p('M3 12s3.6-6 9-6 9 6 9 6-3.6 6-9 6-9-6-9-6z') + ci(12, 12, 2.2, False),
    'Home': p('M3 11l9-7 9 7') + p('M6 10v10h12V10'),
    'HomeFill': p('M3 11l9-7 9 7v10H3z', True),
    'Leaf': p('M5 19c0-8 5-13 15-14 0 10-5 15-15 14z') + ln(5, 19, 15, 9),
    'Link': p('M10 14a4 4 0 0 1 0-5.6l2-2a4 4 0 0 1 5.6 5.6l-1 1') + p('M14 10a4 4 0 0 1 0 5.6l-2 2a4 4 0 0 1-5.6-5.6l1-1'),
    'Connect': ci(7, 12, 2.5, False) + ci(17, 12, 2.5, False) + ln(9.5, 12, 14.5, 12),
    'Mail': rc(3, 6, 18, 12) + pl(3, 7, 12, 14, 21, 7),
    'Send': p('M4 12L20 4l-5 16-4-7z') + ln(11, 13, 20, 4),
    'SendFill': p('M4 12L20 4l-5 16-4-7z', True),
    'Mute': p('M4 10h4l5-4v12l-5-4H4z') + ln(16, 10, 20, 14) + ln(20, 10, 16, 14),
    'Volume': p('M4 10h4l5-4v12l-5-4H4z') + p('M16 9a4 4 0 0 1 0 6') + p('M18.5 6.5a8 8 0 0 1 0 11'),
    'Speakers': p('M4 9h3l4-3v12l-4-3H4z') + p('M15 9h2l4-3v12l-4-3h-2'),
    'MixVolumes': ln(4, 7, 13, 7) + ci(16, 7, 2, False) + ln(8, 12, 20, 12) + ci(6, 12, 2, False) + ln(4, 17, 12, 17) + ci(15, 17, 2, False),
    'Move': ln(12, 4, 12, 20) + ln(4, 12, 20, 12) + pl(9, 7, 12, 4, 15, 7) + pl(9, 17, 12, 20, 15, 17) + pl(7, 9, 4, 12, 7, 15) + pl(17, 9, 20, 12, 17, 15),
    'Play': p('M8 5l11 7-11 7z'),
    'PlaySolid': p('M8 5l11 7-11 7z', True),
    'Pause': ln(9, 5, 9, 19) + ln(15, 5, 15, 19),
    'PauseBold': '<path d="M9 5v14M15 5v14" stroke-width="4"/>',
    'SkipBack': ln(6, 5, 6, 19) + p('M19 5l-11 7 11 7z'),
    'SkipForward': p('M5 5l11 7-11 7z') + ln(18, 5, 18, 19),
    'Save': rc(4, 4, 16, 16) + rc(8, 4, 8, 5) + rc(8, 14, 8, 6),
    'SaveAs': rc(3, 4, 12, 16) + rc(6, 4, 6, 5) + ln(14, 15, 20, 9) + ln(17, 21, 20, 18),
    'SaveCopy': rc(3, 4, 12, 14) + rc(6, 4, 6, 4) + p('M9 9v12h12V9z'),
    'Sync': p('M4 12a8 8 0 0 1 13-6') + pl(17, 3, 17, 7, 13, 7) + p('M20 12a8 8 0 0 1-13 6') + pl(7, 21, 7, 17, 11, 17),
    'Update': p('M20 12a8 8 0 1 1-2.4-5.7') + pl(18, 3, 18, 7, 14, 7) + ln(12, 16, 12, 9) + pl(9, 12, 12, 9, 15, 12),
    'Rotate': p('M20 12a8 8 0 1 1-3.2-6.4') + pl(17, 2, 17, 6, 13, 6),
    'History': p('M4 12a8 8 0 1 0 2.6-5.9') + pl(4, 4, 4, 8, 8, 8) + ln(12, 8, 12, 12) + ln(12, 12, 15.5, 14),
    'Return': ln(20, 5, 20, 12) + p('M20 12a4 4 0 0 1-4 4H5') + pl(9, 12, 5, 16, 9, 20),
    'Scroll': rc(6, 3, 12, 18) + ln(9, 7, 15, 7) + ln(9, 11, 15, 11) + pl(10, 16, 12, 14, 14, 16),
    'Unit': rc(3, 8, 18, 8) + ln(7, 8, 7, 11) + ln(11, 8, 11, 11) + ln(15, 8, 15, 11),
    'Zoom': ci(11, 11, 6.5, False) + ln(16, 16, 21, 21),
    'ZoomIn': ci(11, 11, 6.5, False) + ln(16, 16, 21, 21) + ln(8, 11, 14, 11) + ln(11, 8, 11, 14),
    'ZoomOut': ci(11, 11, 6.5, False) + ln(16, 16, 21, 21) + ln(8, 11, 14, 11),
    'Search': ci(11, 11, 6.5, False) + ln(16, 16, 21, 21),
    'SearchMirror': ci(11, 11, 6.5, False) + ln(16, 16, 21, 21) + pl(13, 9, 9, 11, 13, 13),
    'Wifi': p('M3 9a14 14 0 0 1 18 0') + p('M6.5 12.5a9 9 0 0 1 11 0') + p('M10 16a4 4 0 0 1 4 0') + ci(12, 19, 0.9),
    'Bluetooth': ln(8, 4, 8, 20) + p('M8 4l8 5-8 5') + p('M8 20l8-5-8-5'),
    'Album': rc(3, 4, 18, 16) + ci(12, 12, 4.5, False) + ci(12, 12, 1),
    'Brush': ln(13, 4, 20, 11) + p('M13 4l7 7-3 3-7-7z') + p('M10 14l-4 4c-1 1-2.5 0-1.5-1.5L8.5 12.5z'),
    'Broom': ln(6, 18, 15, 9) + pl(3, 21, 10, 21, 3, 14),
    'Cloud': p('M7 18a4.5 4.5 0 0 1 .5-9 5.5 5.5 0 0 1 10.5 1.2A3.8 3.8 0 0 1 17.5 18z'),
    'CloudDownload': p('M7 15a4.5 4.5 0 0 1 .5-9 5.5 5.5 0 0 1 10.5 1.2A3.8 3.8 0 0 1 17.5 15') + ln(12, 13, 12, 20) + pl(9, 17, 12, 20, 15, 17),
    'Globe': ci(12, 12, 8, False) + ln(4, 12, 20, 12) + p('M12 4c3 3 3 13 0 16c-3-3-3-13 0-16z'),
    'Language': pl(4, 18, 9, 6, 14, 18) + ln(6, 14, 12, 14) + ln(16, 7, 21, 7) + ln(18.5, 5, 18.5, 12) + pl(15, 14, 21, 20, 15, 20),
    'Heart': p('M12 20s-8-4.8-8-10a4.6 4.6 0 0 1 8-3 4.6 4.6 0 0 1 8 3c0 5.2-8 10-8 10z'),
    'Media': rc(3, 5, 18, 14) + p('M10 9l5 3-5 3z'),
    'Movie': rc(3, 5, 18, 14) + ln(3, 9, 21, 9) + ln(3, 15, 21, 15) + ln(8, 5, 8, 9) + ln(16, 5, 16, 9),
    'Video': rc(3, 6, 13, 12) + p('M16 11l5-3v8l-5-3z'),
    'Music': p('M9 18V6l10-2v12') + ci(6.5, 18, 2.5, False) + ci(16.5, 16, 2.5, False),
    'MusicFolder': p('M3 7h7l2 2h9v10H3z') + ci(10, 15, 1.6) + ln(11.5, 15, 11.5, 10) + ln(11.5, 10, 15, 9.5),
    'Robot': rc(5, 8, 14, 11) + ln(12, 8, 12, 4) + ci(12, 3, 1.3) + ln(9, 16.5, 15, 16.5) + dots((9, 13), (15, 13)),
    'Photo': rc(3, 5, 18, 14) + ci(8, 10, 1.8) + p('M4 17l5-5 4 4 3-3 4 4'),
    'Album2': rc(3, 4, 18, 16),
    'Print': rc(4, 9, 16, 7) + rc(7, 4, 10, 5) + rc(7, 16, 10, 5),
    'Share': ci(6, 12, 2.2, False) + ci(18, 6, 2.2, False) + ci(18, 18, 2.2, False) + ln(8, 11, 16, 7) + ln(8, 13, 16, 17),
    'Tiles': rc(4, 4, 7, 7) + rc(13, 4, 7, 7) + rc(4, 13, 7, 7) + rc(13, 13, 7, 7),
    'Layout': rc(3, 4, 18, 16) + ln(3, 10, 21, 10) + ln(11, 10, 11, 20),
    'Phone': p('M7 3h3l2 5-2.5 2a12 12 0 0 0 4.5 4.5l2-2.5 5 2v3a2 2 0 0 1-2 2C11 19 5 13 5 5a2 2 0 0 1 2-2z'),
    'Camera': p('M3 8h4l2-2h6l2 2h4v11H3z') + ci(12, 13.5, 3.5, False),
    'Delete': ln(4, 7, 20, 7) + p('M6 7l1 13h10l1-13') + p('M9 7V4h6v3') + ln(10, 11, 10, 17) + ln(14, 11, 14, 17),
    'Folder': p('M3 7h7l2 2h9v10H3z'),
    'FolderAdd': p('M3 7h7l2 2h9v10H3z') + ln(12, 11, 12, 17) + ln(9, 14, 15, 14),
    'ZipFolder': p('M3 7h7l2 2h9v10H3z') + ln(12, 9, 12, 19) + ln(11, 11, 13, 13) + ln(13, 13, 11, 15),
    'Filter': p('M4 5h16l-6 7v6l-4 2v-8z'),
    'Market': p('M6 8h12l1 12H5z') + p('M9 8a3 3 0 0 1 6 0'),
    'ShoppingCart': p('M3 5h3l2.5 11h10.5') + p('M7 9h13l-2 6H8.5') + ci(10, 19, 1.4) + ci(17, 19, 1.4),
    'QRCode': rc(3, 3, 6, 6) + rc(15, 3, 6, 6) + rc(3, 15, 6, 6) + dots((15, 15), (18, 15), (15, 18), (18, 18)),
    'Ringer': p('M6 17v-6a6 6 0 0 1 12 0v6z') + ln(10, 20, 14, 20),
    'QuietHours': p('M20 14a8 8 0 1 1-9-11 7 7 0 0 0 9 11z'),
    'SpeedOff': p('M4 16a8 8 0 0 1 16 0') + ln(12, 16, 16, 10) + ln(4, 20, 20, 4),
    'SpeedHigh': p('M4 16a8 8 0 0 1 16 0') + ln(12, 16, 18, 11) + pl(20, 16, 16, 16, 16, 12),
    'SpeedMedium': p('M4 16a8 8 0 0 1 16 0') + ln(12, 16, 17, 14) + pl(20, 16, 16, 16, 16, 12),
    'History2': ci(12, 12, 8, False),
    'Setting': ci(12, 12, 3.2, False) + ''.join(
        ln(round(12 + 6.4 * c, 1), round(12 + 6.4 * s, 1), round(12 + 8.6 * c, 1), round(12 + 8.6 * s, 1))
        for c, s in [(1, 0), (0.71, 0.71), (0, 1), (-0.71, 0.71), (-1, 0), (-0.71, -0.71), (0, -1), (0.71, -0.71)]),
    'Palette': p('M12 4a8 8 0 0 0 0 16c2 0 2-2 2-3s1-2 2-2h2a2 2 0 0 0 2-2 8 8 0 0 0-8-7z') + dots((9, 9), (14, 8), (8, 14)),
    'FitPage': rc(3, 3, 18, 18) + ln(9, 9, 12, 12) + ln(15, 9, 12, 12) + ln(9, 15, 12, 12) + ln(15, 15, 12, 12),
    'FullScreen': pl(4, 9, 4, 4, 9, 4) + pl(15, 4, 20, 4, 20, 9) + pl(20, 15, 20, 20, 15, 20) + pl(9, 20, 4, 20, 4, 15),
    'BackToWindow': rc(3, 3, 13, 13) + p('M8 8h13v13H8z'),
    'Constract': pl(4, 9, 4, 4, 9, 4) + pl(15, 4, 20, 4, 20, 9) + pl(20, 15, 20, 20, 15, 20) + pl(9, 20, 4, 20, 4, 15) + ln(9, 9, 15, 15) + ln(15, 9, 9, 15),
    'Asterisk': ln(12, 4, 12, 20) + ln(5.5, 8, 18.5, 16) + ln(5.5, 16, 18.5, 8),
    'Calories': p('M12 21c4 0 6.5-2.6 6.5-6 0-4-3.5-6-4.5-11-3 2-4 4.5-4 7-1-1-1.5-2-1.5-3-1.5 2-3 4.4-3 7 0 3.4 2.5 6 6.5 6z'),
    'Calendar': rc(3, 5, 18, 16) + ln(3, 10, 21, 10) + ln(8, 3, 8, 7) + ln(16, 3, 16, 7),
    'DateTime': rc(3, 5, 13, 13) + ln(3, 9, 16, 9) + ci(16.5, 16.5, 4.5, False) + ln(16.5, 14, 16.5, 16.5) + ln(16.5, 16.5, 18.5, 17.5),
    'BookShelf': ln(6, 4, 6, 20) + ln(11, 4, 11, 20) + ln(16, 4, 16, 20) + ln(19, 5, 21, 19) + ln(3, 20, 21, 20),
    'LibraryFill': p('M4 5h4v15H4z', True) + p('M10 5h4v15h-4z', True) + p('M16 6l4 1-3 13-4-1z', True),
    'CheckBox': rc(3, 3, 18, 18) + pl(7, 12, 11, 16, 17, 8),
    'Document': p('M6 3h8l4 4v14H6z') + pl(14, 3, 14, 7, 18, 7),
    'QuickNote': p('M5 4h14v16H5z') + ln(8, 9, 16, 9) + ln(8, 13, 16, 13) + ln(8, 17, 12, 17),
    'Dictionary': p('M5 4h9a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z') + ln(5, 17, 17, 17) + ln(9, 7, 13, 7),
    'DictionaryAdd': p('M5 4h9a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z') + ln(5, 17, 13, 17) + ln(11, 7, 11, 13) + ln(8, 10, 14, 10),
    'Education': p('M2 9l10-4 10 4-10 4z') + pl(6, 11, 6, 15, 12, 18) + pl(18, 11, 18, 15, 12, 18),
    'Certificate': rc(4, 3, 16, 12) + ln(7, 7, 17, 7) + ln(7, 11, 13, 11) + ci(16, 16, 3, False) + ln(14, 18, 13, 22) + ln(18, 18, 19, 22),
    'ImageExport': rc(3, 6, 13, 12) + ci(7, 10, 1.5) + p('M4 16l4-4 3 3 3-3 2 2') + ln(20, 5, 20, 15) + pl(17, 12, 20, 15, 23, 12),
    'Download': ln(12, 3, 12, 15) + pl(6, 10, 12, 16, 18, 10) + ln(4, 20, 20, 20),
    'Scroll2': rc(6, 3, 12, 18),
    'Alignment': ln(3, 6, 21, 6) + ln(3, 11, 14, 11) + ln(3, 16, 21, 16) + ln(3, 21, 10, 21),
    'Headphone': p('M4 15v-3a8 8 0 0 1 16 0v3') + rc(3, 14, 4, 6) + rc(17, 14, 4, 6),
    'Megaphone': p('M3 10l10-5v14L3 14z') + p('M13 5h5v14h-5') + ln(6, 14, 6, 19),
    'Projector': rc(3, 6, 13, 10) + ci(9.5, 11, 2, False) + p('M16 9l5-4v14l-5-4z'),
    'PageLeft': p('M7 3h7l4 4v14H7z') + pl(13, 10, 9, 13, 13, 16),
    'PageRight': p('M7 3h7l4 4v14H7z') + pl(11, 10, 15, 13, 11, 16),
    'EraseTool': p('M8 18l-4-4 8-8 6 6-6 6z') + ln(6, 20, 20, 20),
    'Highlight': p('M5 14l6-9 5 3-6 9z') + ln(3, 20, 21, 20),
    'PieSingle': p('M12 4a8 8 0 1 0 8 8h-8z') + ln(12, 12, 20, 12),
    'StopWatch': ci(12, 13, 6.5, False) + ln(12, 13, 12, 9) + ln(12, 13, 14.5, 14.5) + ln(9, 3, 15, 3) + ln(12, 3, 12, 6),
    'Basketball': ci(12, 12, 8, False) + ln(4, 12, 20, 12) + ln(12, 4, 12, 20) + p('M6.5 6.5c4 3.5 4 7.5 0 11') + p('M17.5 6.5c-4 3.5-4 7.5 0 11'),
    'Brightness': ci(12, 12, 4, False) + ''.join(
        ln(round(12 + 6.5 * c, 1), round(12 + 6.5 * s, 1), round(12 + 9 * c, 1), round(12 + 9 * s, 1))
        for c, s in [(1, 0), (0.71, 0.71), (0, 1), (-0.71, 0.71), (-1, 0), (-0.71, -0.71), (0, -1), (0.71, -0.71)]),
    'Microphone': p('M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0z') + p('M6 11a6 6 0 0 0 12 0') + ln(12, 17, 12, 21) + ln(8, 21, 16, 21),
    'Fingerprint': p('M12 4a8 8 0 0 1 8 8') + p('M4 12a8 8 0 0 1 5-7.4') + p('M6.5 18a10 10 0 0 0 1.5-6 4 4 0 0 1 8 0c0 2 .3 4 1 6') + p('M12 20c1-2 1.5-4 1.5-6'),
    'Application': rc(3, 4, 18, 16) + ln(3, 8, 21, 8) + dots((6, 6), (9, 6), (12, 6)),
    'Transparent': rc(3, 3, 18, 18) + p('M3 3h6v6H3z', True) + p('M15 3h6v6h-6z', True) + p('M9 9h6v6H9z', True) + p('M3 15h6v6H3z', True) + p('M15 15h6v6h-6z', True),
    'ClearSelection': pl(3, 8, 3, 3, 8, 3) + pl(16, 3, 21, 3, 21, 8) + pl(21, 16, 21, 21, 16, 21) + pl(8, 21, 3, 21, 3, 16) + ln(9, 9, 15, 15) + ln(15, 9, 9, 15),
    'BackgroundColor': rc(4, 4, 16, 16) + p('M4 13h16v7H4z', True),
    'GitHub': ci(12, 12, 8.5, False) + pl(9, 9, 6, 12, 9, 15) + pl(15, 9, 18, 12, 15, 15),
    'PowerButton': ln(12, 4, 12, 11) + p('M7 7a7 7 0 1 0 10 0'),
    'EmojiTabSymbols': ci(12, 12, 8, False) + dots((9, 10), (15, 10)) + p('M8.5 14a4.5 4.5 0 0 0 7 0'),
    'ExpressiveInputEntry': rc(2, 7, 20, 11) + dots((6, 11), (9, 11), (12, 11), (15, 11), (18, 11)) + ln(8, 15, 16, 15),
    'ClippingTool': pl(8, 3, 8, 16, 21, 16) + pl(3, 8, 16, 8, 16, 21),
    'People': ci(9, 9, 3, False) + p('M3.5 20a5.5 5.5 0 0 1 11 0') + ci(17, 8, 2.4, False) + p('M15 14.6a5 5 0 0 1 5.5 5.4'),
    'Frigid': ln(12, 3, 12, 21) + ln(4.5, 7.5, 19.5, 16.5) + ln(4.5, 16.5, 19.5, 7.5) + ln(9.5, 4.6, 12, 7) + ln(14.5, 4.6, 12, 7) + ln(9.5, 19.4, 12, 17) + ln(14.5, 19.4, 12, 17),
    'ChevronDown': pl(6, 9, 12, 15, 18, 9),
    'ChevronRight': pl(9, 6, 15, 12, 9, 18),
    'ChevronDownMed': pl(8, 10, 12, 14, 16, 10),
    'ChevronRightMed': pl(10, 8, 14, 12, 10, 16),
    'CareUpSolid': p('M12 7l7 9H5z', True),
    'CareDownSolid': p('M12 17l7-9H5z', True),
    'CareLeftSolid': p('M7 12l9-7v14z', True),
    'CareRightSolid': p('M17 12L8 5v14z', True),
}

# ---------------------------------------------------------------- 工业控制
# 同一套语言：24 网格、2px 描边、斜切角与 45 度件，全部可单色着色
INDUSTRIAL = {
    # 电机：机身 + 输出轴 + 安装脚
    'Motor': ci(10, 11, 5, False) + ln(15, 11, 21, 11) + ln(5, 17, 15, 17) + ln(7, 17, 7, 20) + ln(13, 17, 13, 20),
    # 阀门：蝶阀符号 + 阀杆 + 手轮
    'Valve': p('M4 7l7 5-7 5z') + p('M20 7l-7 5 7 5z') + ln(12, 4, 12, 7) + ln(8.5, 4, 15.5, 4),
    # 泵：泵壳 + 入口 + 出口 + 流向
    'Pump': ci(11, 13, 6, False) + ln(11, 7, 11, 3) + ln(17, 13, 21, 13) + p('M9 10l4 3-4 3z'),
    # 风机：机壳 + 三片 120 度均布叶轮 + 轮毂
    'Fan': ci(12, 12, 8, False) + p('M9.5 4L14.5 4 12 10z') + p('M20.2 13.8L17.7 18.2 13.7 13z')
    + p('M6.3 18.2L3.8 13.8 10.3 13z') + ci(12, 12, 1.2),
    # 输送线：皮带 + 滚筒 + 工件
    'Conveyor': rc(2, 13, 20, 6) + ci(6, 16, 1.6) + ci(18, 16, 1.6) + rc(9, 7, 6, 6),
    # 直角坐标机械臂：立柱 + 横梁 + 滑座 + 夹爪
    'RobotArm': ln(3, 20, 9, 20) + ln(6, 20, 6, 4) + ln(6, 4, 21, 4) + ln(15, 4, 15, 12) + ln(12, 12, 18, 12) + ln(12, 12, 12, 16) + ln(18, 12, 18, 16),
    # 控制器 / PLC：本体 + 端子 + 出线
    'Plc': rc(3, 5, 13, 14) + rc(6, 8, 3, 3) + rc(6, 13, 3, 3) + ln(16, 9, 21, 9) + ln(16, 14, 21, 14),
    # 传感器：探头 + 发射波
    'Sensor': rc(3, 8, 5, 8) + p('M10 9.5a5 5 0 0 1 0 5') + p('M13 7.5a8 8 0 0 1 0 9') + ci(20, 12, 1),
    # 温度：温度计 + 刻度
    'Thermometer': p('M10 14.5V6a2 2 0 0 1 4 0v8.5a4 4 0 1 1-4 0z') + ci(12, 16.5, 1.6) + ln(16, 7, 19, 7) + ln(16, 10, 18, 10) + ln(16, 13, 19, 13),
    # 压力：表盘 + 指针 + 轴心
    'Gauge': ci(12, 12, 7, False) + ln(12, 12, 16, 7.5) + ci(12, 12, 1.3),
    # 流量：管段 + 流向
    'Flow': ln(3, 8, 21, 8) + ln(3, 16, 21, 16) + ln(8, 12, 15, 12) + pl(12, 9.5, 15, 12, 12, 14.5),
    # 储罐 / 料仓：罐体 + 液位线
    'Tank': rc(5, 5, 14, 15) + ln(5, 9, 19, 9) + ln(5, 16, 19, 16),
    # 条码：工位扫码
    'Barcode': ln(4, 6, 4, 18) + ln(6.5, 6, 6.5, 18) + ln(9, 6, 9, 18) + ln(11.5, 6, 11.5, 18) + ln(14.5, 6, 14.5, 18) + ln(17, 6, 17, 18) + ln(20, 6, 20, 18),
    # RFID：标签 + 射频波
    'Rfid': rc(3, 8, 11, 9) + p('M16.5 9.5a4 4 0 0 1 0 5') + p('M19.5 6.5a8 8 0 0 1 0 11'),
    # 气缸 / 液压缸：缸体 + 活塞杆
    'Cylinder': rc(3, 8, 12, 8) + ln(7, 8, 7, 16) + ln(15, 12, 21, 12),
    # 轴承：外圈 + 内圈 + 滚珠
    'Bearing': ci(12, 12, 8, False) + ci(12, 12, 3, False) + dots((12, 4.6), (19.4, 12), (12, 19.4), (4.6, 12)),
    # 变频器：面板 + 输出波形
    'Inverter': rc(3, 5, 18, 14) + ln(7, 9, 12, 9) + p('M7 14c1-3 2-3 3 0s2 3 3 0'),
    # 伺服：驱动器 + 电机 + 轴
    'Servo': rc(4, 7, 10, 10) + ci(18, 12, 3, False) + ln(14, 12, 15, 12),
    # 急停：八角按钮 + 感叹号
    'EStop': p('M8.5 3h7l5 5v7l-5 5h-7l-5-5V8z') + ln(12, 8, 12, 13) + ci(12, 16, 1),
    # 无线 / 信号：天线 + 覆盖弧
    'Antenna': ln(9, 21, 15, 21) + ln(12, 21, 12, 10) + pl(9, 13, 12, 10, 15, 13) + p('M6 8a9 9 0 0 1 12 0'),
}

ICONS.update(INDUSTRIAL)

# 别名（枚举里同名不同值，或我临时用的占位键）
ICONS['BookShelf'] = ICONS['BookShelf']
ICONS['Album'] = ICONS['Album']
ICONS['Scroll'] = ICONS['Scroll']

# ---------------------------------------------------------------- 其它小图标
CHECK_BOX = {
    'Accept': pl(3, 7, 6, 10, 11, 3),
    'PartialAccept': ln(3, 7, 10, 7),
}

SPIN = {
    'Up': pl(3, 9, 8, 4, 13, 9),
    'Down': pl(3, 4, 8, 9, 13, 4),
}

INFO_BAR = {
    'Info': ci(8, 8, 6.5, False) + ln(8, 7.5, 8, 11.5) + ci(8, 5, 0.9),
    'Success': ci(8, 8, 6.5, False) + pl(4.8, 8, 7, 10.3, 11.3, 5.5),
    'Warning': p('M8 2.5l6 11H2z') + ln(8, 6, 8, 9.5) + ci(8, 11.5, 0.8),
    'Error': ci(8, 8, 6.5, False) + ln(5.4, 5.4, 10.6, 10.6) + ln(10.6, 5.4, 5.4, 10.6),
}

TABLE_VIEW = {
    'Up': pl(2.5, 8, 6, 4, 9.5, 8),
    'Down': pl(2.5, 4, 6, 8, 9.5, 4),
}

TREE_VIEW = {
    'TreeViewOpen': pl(4, 6, 9, 12, 14, 6),
    'TreeViewClose': pl(6, 4, 12, 9, 6, 14),
}

INFO_COLORS = {
    'Info': ('#1f6fd0', '#8ab8f0'),
    'Success': ('#1f7a3d', '#7ddc9a'),
    'Warning': ('#a35d00', '#ffc46b'),
    'Error': ('#b02a1f', '#ff8f85'),
}


# ---------------------------------------------------------------- 输出
def build_svg(inner, color, size=16):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 24 24">\n'
            '<g fill="none" stroke="%s" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round">%s</g>\n</svg>\n') % (size, size, color, inner.replace('{C}', color))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def enum_values():
    src = open(ICON_SRC, encoding='utf-8').read()
    body = src.split('class PulseIcon(PulseIconBase, Enum):')[1].split('def path(')[0]
    vals = []
    for _name, v in re.findall(r'^\s+([A-Z][A-Z0-9_]*)\s*=\s*"([^"]+)"', body, re.M):
        if v not in vals:
            vals.append(v)
    return vals


def main():
    values = enum_values()
    missing = [v for v in values if v not in ICONS]
    if missing:
        raise SystemExit('这些枚举值还没有几何定义: %s' % missing)

    n = 0
    for v in values:
        for color, name in ((BLACK, 'black'), (WHITE, 'white')):
            write(os.path.join(OUT, '%s_%s.svg' % (v, name)), build_svg(ICONS[v], color, 16))
            n += 1

    for v, inner in CHECK_BOX.items():
        for color, name in ((BLACK, 'black'), (WHITE, 'white')):
            write(os.path.join(OUT, 'check_box', '%s_%s.svg' % (v, name)), build_svg(inner, color, 13))
            n += 1

    for v, inner in SPIN.items():
        for color, name in ((BLACK, 'black'), (WHITE, 'white')):
            write(os.path.join(OUT, 'spin_box', '%s_%s.svg' % (v, name)), build_svg(inner, color, 16))
            n += 1

    for v, inner in INFO_BAR.items():
        light, dark = INFO_COLORS[v]
        write(os.path.join(OUT, 'info_bar', '%s_light.svg' % v), build_svg(inner, light, 16))
        write(os.path.join(OUT, 'info_bar', '%s_dark.svg' % v), build_svg(inner, dark, 16))
        n += 2

    for v, inner in TABLE_VIEW.items():
        for color, name in ((BLACK, 'black'), (WHITE, 'white')):
            write(os.path.join(OUT, 'table_view', '%s_%s.svg' % (v, name)), build_svg(inner, color, 12))
            n += 1

    for v, inner in TREE_VIEW.items():
        for color, name in ((BLACK, 'black'), (WHITE, 'white')):
            write(os.path.join(OUT, 'tree_view', '%s_%s.svg' % (v, name)), build_svg(inner, color, 12))
            n += 1

    # 标题栏关闭按钮：沿用 1.5:1 的横向画布，配合 48x40 的按钮按比例缩放
    close_svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="16" viewBox="0 0 24 16">\n'
                 '<g fill="none" stroke="%s" stroke-width="1.5" stroke-linecap="round">'
                 '<path d="M8 5L16 11"/><path d="M16 5L8 11"/></g>\n</svg>\n') % BLACK
    write(os.path.join(OUT, 'window', 'close.svg'), close_svg)
    n += 1

    print('生成 %d 个 SVG（PulseIcon %d 个唯一图标）-> %s' % (n, len(values), OUT))


if __name__ == '__main__':
    main()
