# coding: utf-8
"""装配 pulseui 的资源树并生成 qrc。

来源：assets/pulsewidgets_qt5、assets/pulseframelesswindow_qt5（从旧 resource.py 还原）
目标（prefix = /pulseui）：
    assets/qss/light/*.qss, assets/qss/dark/*.qss
    assets/png/acrylic/noise.png
    assets/png/color_dialog/HuePanel.png
    assets/png/folder_list_dialog/*.png
    assets/i18n/pulseui.<locale>.qm
    assets/icons/**            （由 build_icons.py 生成，本脚本只做校验）
最后写 assets/pulseui.qrc 并调用 pyrcc5 生成 pulseui/_rc/resource.py。
"""
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'assets', 'pulsewidgets_qt5')
DST = os.path.join(ROOT, 'assets')
PREFIX = 'pulseui'
QRC = os.path.join(DST, 'pulseui.qrc')
RESOURCE = os.path.join(ROOT, 'pulseui', '_rc', 'resource.py')

# qss 里的资源路径在源目录里还带着老的 images/ 前缀，拷到 assets/qss 时统一改到 icons/
QSS_URL_FIX = [
    (':/pulseui/images/table_view/', ':/pulseui/icons/table_view/'),
    (':/pulseui/images/tree_view/', ':/pulseui/icons/tree_view/'),
]


def copy_qss():
    n = 0
    for theme in ('light', 'dark'):
        src = os.path.join(SRC, 'qss', theme)
        dst = os.path.join(DST, 'qss', theme)
        os.makedirs(dst, exist_ok=True)
        for fn in sorted(os.listdir(src)):
            text = open(os.path.join(src, fn), encoding='utf-8').read()
            for old, new in QSS_URL_FIX:
                text = text.replace(old, new)
            open(os.path.join(dst, fn), 'w', encoding='utf-8', newline='\n').write(text)
            n += 1
    return n


def copy_png():
    n = 0
    for sub in ('acrylic', 'color_dialog', 'folder_list_dialog'):
        src = os.path.join(SRC, 'images', sub)
        dst = os.path.join(DST, 'png', sub)
        os.makedirs(dst, exist_ok=True)
        for fn in sorted(os.listdir(src)):
            shutil.copyfile(os.path.join(src, fn), os.path.join(dst, fn))
            n += 1
    return n


def copy_i18n():
    src = os.path.join(SRC, 'i18n')
    dst = os.path.join(DST, 'i18n')
    os.makedirs(dst, exist_ok=True)
    n = 0
    for fn in sorted(os.listdir(src)):
        new = fn.replace('pulsewidgets_qt5.', PREFIX + '.')
        shutil.copyfile(os.path.join(src, fn), os.path.join(dst, new))
        n += 1
    return n


def collect():
    """返回 [(磁盘绝对路径, qrc 内相对路径)]。"""
    files = []
    for top in ('qss', 'png', 'i18n', 'icons'):
        base = os.path.join(DST, top)
        for dirpath, _dirs, names in os.walk(base):
            for fn in sorted(names):
                full = os.path.join(dirpath, fn)
                files.append((full, os.path.relpath(full, DST).replace('\\', '/')))
    return files


def write_qrc(files):
    lines = ['<RCC>', '    <qresource prefix="/%s">' % PREFIX]
    for _full, rel in files:
        lines.append('        <file>%s</file>' % rel)
    lines += ['    </qresource>', '</RCC>', '']
    open(QRC, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    return len(files)


def compile_qrc():
    pyrcc5 = os.path.join(os.path.dirname(sys.executable), 'pyrcc5.exe')
    os.makedirs(os.path.dirname(RESOURCE), exist_ok=True)
    cmd = [pyrcc5, '-o', RESOURCE, QRC]
    print(' '.join(cmd))
    subprocess.run(cmd, check=True)
    return os.path.getsize(RESOURCE)


def main():
    print('qss: %d 个' % copy_qss())
    print('png: %d 个' % copy_png())
    print('i18n: %d 个' % copy_i18n())
    files = collect()
    missing = []
    for rel_need in [('icons', 'Add_black.svg'), ('icons/check_box', 'Accept_black.svg'),
                     ('icons/info_bar', 'Info_light.svg'), ('icons/window', 'close.svg'),
                     ('png/acrylic', 'noise.png'), ('png/color_dialog', 'HuePanel.png')]:
        if not os.path.exists(os.path.join(DST, *rel_need)):
            missing.append('/'.join(rel_need))
    if missing:
        raise SystemExit('资源缺失: %s' % missing)
    print('qrc: %d 个条目' % write_qrc(files))
    print('resource.py: %.1f KB' % (compile_qrc() / 1024))


if __name__ == '__main__':
    main()
