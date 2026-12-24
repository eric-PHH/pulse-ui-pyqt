# coding: utf-8
"""
把 other_reference_projects 下的两个库重排成新的包结构 pulseui。

只改「结构」：文件位置 + 包内导入路径。类名/函数名/实现一律不动。
原库保持不动，作为备份。

相对导入按「新模块 -> 新目标模块」重新计算点号，保持相对导入风格，
以后整包改名只需重命名目录。

用法：
    python tools\\restructure_lib.py --dry-run   # 打印映射表
    python tools\\restructure_lib.py             # 生成 pulseui/
"""
import argparse
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'other_reference_projects')
SRC_MAIN = os.path.join(BASE, 'pulsewidgets_qt5')
SRC_WIN = os.path.join(BASE, 'pulseframelesswindow_qt5')
DST = os.path.join(ROOT, 'pulseui')

OLD_MAIN = 'pulsewidgets_qt5'
OLD_WIN = 'pulseframelesswindow_qt5'
WIN_NEW_PREFIX = 'window/frameless'

MAP = {}


def m(old, new):
    MAP[old] = new


# ---- 基础设施
m('common/config', 'core/config')
m('common/router', 'core/router')
m('common/overload', 'core/overload')
m('common/exception_handler', 'core/exception_handler')
m('common/screen', 'core/screen')
m('common/translator', 'core/translator')
m('common/auto_wrap', 'core/auto_wrap')
m('common/image_utils', 'core/image_utils')

m('common/style_sheet', 'theme/style_sheet')
m('common/color', 'theme/color')
m('common/theme_listener', 'theme/listener')
m('common/font', 'theme/font')

m('common/icon', 'icons/icon')

m('common/animation', 'anim/animation')
m('common/smooth_scroll', 'anim/smooth_scroll')

m('_rc', '_rc')
m('_rc/resource', '_rc/resource')

# ---- 基础控件
for _n in ('button', 'check_box', 'combo_box', 'model_combo_box', 'label',
           'line_edit', 'slider', 'spin_box', 'switch_button', 'progress_bar',
           'progress_ring', 'separator', 'icon_widget', 'info_badge',
           'pips_pager', 'flip_view', 'cycle_list_widget'):
    m('components/widgets/%s' % _n, 'widgets/basic/%s' % _n)

# ---- 容器类控件
for _n in ('card_widget', 'scroll_area', 'scroll_bar', 'stacked_widget',
           'list_view', 'tree_view', 'table_view', 'tab_view', 'command_bar'):
    m('components/widgets/%s' % _n, 'widgets/container/%s' % _n)

for _n in ('expand_layout', 'flow_layout', 'v_box_layout'):
    m('components/layout/%s' % _n, 'widgets/container/layout/%s' % _n)

# ---- 反馈类控件
for _n in ('info_bar', 'teaching_tip', 'tool_tip', 'state_tool_tip',
           'flyout', 'menu'):
    m('components/widgets/%s' % _n, 'widgets/feedback/%s' % _n)

for _n in ('color_dialog', 'dialog', 'folder_list_dialog', 'mask_dialog_base',
           'message_box_base', 'message_dialog'):
    m('components/dialog_box/%s' % _n, 'widgets/feedback/dialog_box/%s' % _n)

for _n in ('acrylic_combo_box', 'acrylic_flyout', 'acrylic_line_edit',
           'acrylic_menu', 'acrylic_tool_tip', 'acrylic_widget'):
    m('components/material/%s' % _n, 'widgets/feedback/acrylic/%s' % _n)

m('components/widgets/acrylic_label', 'widgets/feedback/acrylic/acrylic_label')

# ---- 导航
for _n in ('breadcrumb', 'navigation_bar', 'navigation_interface',
           'navigation_panel', 'navigation_widget', 'pivot',
           'segmented_widget'):
    m('components/navigation/%s' % _n, 'widgets/nav/%s' % _n)

# ---- 设置卡片
for _n in ('custom_color_setting_card', 'expand_setting_card',
           'folder_list_setting_card', 'options_setting_card',
           'setting_card', 'setting_card_group'):
    m('components/settings/%s' % _n, 'widgets/settings/%s' % _n)

# ---- 日期时间
for _n in ('calendar_picker', 'calendar_view', 'date_picker',
           'fast_calendar_view', 'picker_base', 'time_picker'):
    m('components/date_time/%s' % _n, 'widgets/datetime/%s' % _n)

# ---- 多媒体
for _n in ('media_play_bar', 'media_player', 'video_widget'):
    m('multimedia/%s' % _n, 'widgets/media/%s' % _n)

# ---- 窗口
m('window/pulse_window', 'window/main_window')
m('window/splash_screen', 'window/splash_screen')
m('window/stacked_widget', 'window/stacked_widget')
m('components/widgets/frameless_window', 'window/frameless_window')

# ---- 包级映射（__init__ 里的 from .xxx import *）
m('common', 'core')
m('components', 'widgets')
m('components/widgets', 'widgets/basic')
m('components/layout', 'widgets/container/layout')
m('components/dialog_box', 'widgets/feedback/dialog_box')
m('components/material', 'widgets/feedback/acrylic')
m('components/navigation', 'widgets/nav')
m('components/settings', 'widgets/settings')
m('components/date_time', 'widgets/datetime')
m('multimedia', 'widgets/media')
m('window', 'window')

IMPORT_RE = re.compile(
    r'^(?P<indent>[ \t]*)from[ \t]+(?P<dots>\.+)(?P<mod>[\w\.]*)[ \t]+import[ \t]+(?P<names>\([^)]*\)|[^\n#]+)',
    re.M)

INIT_OLD_MODULES = set()
ALL_OLD_MODULES = set()


def to_mod(path):
    return path.replace('/', '.')


def read(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def write(path, text):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def is_init(mod):
    return mod in INIT_OLD_MODULES


def resolve_old(cur_old, dots, mod):
    parts = cur_old.split('.') if is_init(cur_old) else cur_old.split('.')[:-1]
    up = len(dots) - 1
    if up:
        if up > len(parts):
            return None
        parts = parts[:-up]
    tail = [p for p in mod.split('.') if p] if mod else []
    return '.'.join(parts + tail)


def rel_import(cur_new, tgt_new, is_pkg=False):
    """current new module/package -> target new module, 输出相对前缀"""
    cur_pkg = cur_new.split('.') if is_pkg else cur_new.split('.')[:-1]
    tgt = tgt_new.split('.')
    i = 0
    limit = min(len(cur_pkg), len(tgt) - 1)
    while i < limit and cur_pkg[i] == tgt[i]:
        i += 1
    dots = '.' * (len(cur_pkg) - i + 1)
    return (dots + '.'.join(tgt[i:])) if tgt[i:] else dots


INIT_NEW_MODULES = set()


def rewrite_text(text, cur_old, cur_new, unresolved):
    def repl(mo):
        old_abs = resolve_old(cur_old, mo.group('dots'), mo.group('mod') or '')
        if old_abs is None or not old_abs.startswith(OLD_MAIN + '.') and old_abs != OLD_MAIN:
            unresolved.append(mo.group(0).strip())
            return mo.group(0)
        old_rel = '' if old_abs == OLD_MAIN else old_abs[len(OLD_MAIN) + 1:]
        key = old_rel.replace('.', '/')
        if key not in MAP:
            unresolved.append('%s  (key=%r)' % (mo.group(0).strip(), key))
            return mo.group(0)
        tgt_new = to_mod(MAP[key])
        return '%sfrom %s import %s' % (mo.group('indent'),
                                        rel_import(cur_new, tgt_new, is_pkg=is_init(cur_old)),
                                        mo.group('names'))

    return IMPORT_RE.sub(repl, text)


def collect():
    global INIT_OLD_MODULES, ALL_OLD_MODULES
    for root, pkg in ((SRC_MAIN, OLD_MAIN), (SRC_WIN, OLD_WIN)):
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d != '__pycache__']
            for fn in filenames:
                if not fn.endswith('.py'):
                    continue
                rel = os.path.relpath(os.path.join(dirpath, fn), root)[:-3].replace(os.sep, '.')
                is_pkg_init = rel == '__init__' or rel.endswith('.__init__')
                if is_pkg_init:
                    rel = rel[:-len('.__init__')] if rel != '__init__' else ''
                mod = pkg + ('.' + rel if rel else '')
                ALL_OLD_MODULES.add(mod)
                if is_pkg_init:
                    INIT_OLD_MODULES.add(mod)


# ------------------------------------------------------------------ 导出表分桶
EXPORT_RE = re.compile(r'^from[ \t]+\.(?P<mod>[\w\.]+)[ \t]+import[ \t]+(?P<names>\([^)]*\)|[^\n#]+)', re.M)


def parse_exports(init_old_module, init_path):
    """解析老的 __init__，返回 [(old_target_module, names_str)]"""
    out = []
    text = read(init_path)
    cur_old = init_old_module
    for mo in EXPORT_RE.finditer(text):
        old_abs = resolve_old(cur_old, '.', mo.group('mod'))
        out.append((old_abs, mo.group('names').strip()))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    collect()
    plan = []           # (src, dst, cur_old, cur_new, kind)  kind: 'main'|'win'|'init'
    problems = []

    # 主库
    for dirpath, dirnames, filenames in os.walk(SRC_MAIN):
        dirnames[:] = [d for d in dirnames if d != '__pycache__']
        for fn in filenames:
            if not fn.endswith('.py'):
                continue
            src = os.path.join(dirpath, fn)
            rel = os.path.relpath(src, SRC_MAIN)[:-3].replace(os.sep, '/')
            cur_old = OLD_MAIN + ('.' + rel.replace('/', '.') if rel != '__init__' else '')
            if fn == '__init__.py':
                if rel == '__init__':
                    continue  # 顶层 __init__ 手写
                key = os.path.dirname(rel)
                if key in MAP:
                    cur_new = to_mod(MAP[key])
                else:
                    problems.append('未映射的包: %s' % key)
                    continue
                plan.append((src, os.path.join(DST, MAP[key], '__init__.py'),
                             OLD_MAIN + '.' + rel[:-len('/__init__')].replace('/', '.'),
                             cur_new, 'init'))
                continue
            if rel not in MAP:
                problems.append('未映射模块: %s' % rel)
                continue
            cur_new = to_mod(MAP[rel])
            plan.append((src, os.path.join(DST, MAP[rel] + '.py'), cur_old, cur_new, 'main'))

    # 无边框库：整体搬运，内层相对导入原样保留
    for dirpath, dirnames, filenames in os.walk(SRC_WIN):
        dirnames[:] = [d for d in dirnames if d != '__pycache__']
        for fn in filenames:
            if not fn.endswith('.py'):
                continue
            src = os.path.join(dirpath, fn)
            rel = os.path.relpath(src, SRC_WIN)[:-3].replace(os.sep, '/')
            if rel == '__init__':
                new_rel = WIN_NEW_PREFIX + '/__init__'
                cur_old = OLD_WIN
            elif rel.endswith('/__init__'):
                new_rel = WIN_NEW_PREFIX + '/' + rel[:-len('/__init__')] + '/__init__'
                cur_old = OLD_WIN + '.' + rel[:-len('/__init__')].replace('/', '.')
            else:
                new_rel = WIN_NEW_PREFIX + '/' + rel
                cur_old = OLD_WIN + '.' + rel.replace('/', '.')
            cur_new = to_mod(new_rel)
            plan.append((src, os.path.join(DST, new_rel + '.py'), cur_old, cur_new, 'win'))

    if args.dry_run:
        print('%-52s -> %s' % ('old module', 'new module'))
        for src, dst, cur_old, cur_new, kind in plan:
            print('%-52s -> %s  [%s]' % (cur_old, cur_new, kind))
        print('\n共 %d 个模块' % len(plan))
        for p in problems:
            print('!! ' + p)
        return

    if os.path.exists(DST):
        shutil.rmtree(DST)

    unresolved_all = []
    for src, dst, cur_old, cur_new, kind in plan:
        text = read(src)
        unres = []
        if kind == 'main':
            text = rewrite_text(text, cur_old, cur_new, unres)
        elif kind == 'init':
            text = rewrite_text(text, cur_old, cur_new, unres)
        else:  # win：内层相对导入结构未变，原样搬运；跨包绝对引用交给后置修正
            pass
        if unres:
            unresolved_all.append((dst, unres))
        write(dst, text)

    # 顶层与中间层 __init__（用老导出表分桶生成）
    generate_inits(plan)

    # 后置修正：把仍指向旧包名的绝对导入改成相对导入
    fixed = fix_absolute_imports()
    print('后置修正绝对导入: %d 处文件' % fixed)

    print('已生成 %d 个模块 -> %s' % (len(plan), DST))
    for dst, unres in unresolved_all:
        print('  !! 未解析: %s -> %s' % (os.path.relpath(dst, DST), unres))


def fix_absolute_imports():
    """把生成的源码里仍指向旧包名的绝对导入，改成相对导入"""
    abs_re = re.compile(r'^(?P<indent>[ \t]*)from[ \t]+(?P<pkg>pulseframelesswindow_qt5|pulsewidgets_qt5)(?P<rest>[\w\.]*)[ \t]+import[ \t]+(?P<names>\([^)]*\)|[^\n#]+)', re.M)
    changed = 0

    for dirpath, dirnames, filenames in os.walk(DST):
        dirnames[:] = [d for d in dirnames if d != '__pycache__']
        for fn in filenames:
            if not fn.endswith('.py'):
                continue
            path = os.path.join(dirpath, fn)
            rel = os.path.relpath(path, DST)[:-3].replace(os.sep, '/')
            is_pkg_init = rel.endswith('__init__')
            cur_new = rel[:-len('/__init__')] if is_pkg_init else rel
            cur_new = cur_new.replace('/', '.')
            text = read(path)
            if 'pulseframelesswindow_qt5' not in text and 'pulsewidgets_qt5' not in text:
                continue
            hit = [0]

            def repl(mo):
                pkg = mo.group('pkg')
                rest = mo.group('rest').lstrip('.')
                if pkg == 'pulseframelesswindow_qt5':
                    new_tgt = WIN_NEW_PREFIX + ('/' + rest.replace('.', '/') if rest else '')
                else:
                    if rest.replace('.', '/') not in MAP:
                        return mo.group(0)
                    new_tgt = MAP[rest.replace('.', '/')]
                hit[0] += 1
                return '%sfrom %s import %s' % (mo.group('indent'),
                                                rel_import(cur_new, to_mod(new_tgt), is_pkg=is_pkg_init),
                                                mo.group('names'))

            new_text = abs_re.sub(repl, text)
            if new_text != text:
                write(path, new_text)
                changed += 1
    return changed


def split_package_imports(index, group_index=None):
    """把 `from <包> import (A, B)` 拆成按实际模块的导入，避免包级循环导入"""
    group_index = group_index or {}
    def is_pkg(dotted):
        return os.path.isdir(os.path.join(DST, dotted.replace('.', os.sep)))

    def parse_names(names):
        s = names.strip()
        if s.startswith('('):
            s = s[1:]
        if s.endswith(')'):
            s = s[:-1]
        s = s.replace('\\\n', ' ').replace('\n', ' ')
        return [t.strip() for t in s.split(',') if t.strip()]

    changed = 0
    for dirpath, dirnames, filenames in os.walk(DST):
        dirnames[:] = [d for d in dirnames if d != '__pycache__']
        for fn in filenames:
            if not fn.endswith('.py'):
                continue
            path = os.path.join(dirpath, fn)
            rel = os.path.relpath(path, DST)[:-3].replace(os.sep, '/')
            is_init_file = rel.endswith('__init__')
            cur_new = (rel[:-len('/__init__')] if is_init_file else rel).replace('/', '.')
            text = read(path)
            touched = [False]

            def repl(mo):
                tgt = _new_target(cur_new, is_init_file, mo.group('dots'), mo.group('mod') or '')
                if not tgt or not is_pkg(tgt):
                    return mo.group(0)
                names = parse_names(mo.group('names'))
                if not names or '*' in names:
                    return mo.group(0)
                table = index.get(tgt, {})
                fallback = group_index.get(tgt, {})
                groups = {}
                leftovers = []
                for tok in names:
                    base = tok.split(' as ')[0].strip()
                    mod = table.get(base) or fallback.get(base)
                    if mod:
                        groups.setdefault(mod, []).append(tok)
                    else:
                        leftovers.append(tok)
                if not groups:
                    return mo.group(0)
                indent = mo.group('indent')
                out = []
                for mod, toks in groups.items():
                    out.append(_fmt_import(indent, rel_import(cur_new, to_mod(mod), is_pkg=is_init_file), toks))
                if leftovers:
                    out.append(_fmt_import(indent, mo.group('dots') + (mo.group('mod') or ''), leftovers))
                touched[0] = True
                return '\n'.join(out)

            new_text = IMPORT_RE.sub(repl, text)
            if touched[0]:
                write(path, new_text)
                changed += 1
    return changed


def _fmt_import(indent, prefix, toks):
    """生成一行或多行 import，超过 100 列时用括号折行"""
    one = '%sfrom %s import %s' % (indent, prefix, ', '.join(toks))
    if len(one) <= 100:
        return one
    lines, cur = [], ''
    for tok in toks:
        piece = tok if not cur else ', ' + tok
        if cur and len(indent) + 4 + len(cur) + len(piece) > 96:
            lines.append(cur + ',')
            cur = tok
        else:
            cur += piece
    lines.append(cur)
    body = '\n'.join(indent + ' ' * 4 + l for l in lines)
    return '%sfrom %s import (%s)' % (indent, prefix, body)


def _new_target(cur_new, is_init_file, dots, mod):
    pkg = cur_new.split('.') if is_init_file else cur_new.split('.')[:-1]
    up = len(dots) - 1
    if up > len(pkg):
        return None
    pkg = pkg[:len(pkg) - up] if up else pkg
    tail = [p for p in mod.split('.') if p]
    return '.'.join(pkg + tail)


def _public_names(src_file):
    """AST 解析模块顶层定义的公开名，用于展开 `from x import *`"""
    import ast
    with open(src_file, 'r', encoding='utf-8') as f:
        tree = ast.parse(f.read(), src_file)
    out = []
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if not node.name.startswith('_'):
                out.append(node.name)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and not t.id.startswith('_'):
                    out.append(t.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if not node.target.id.startswith('_'):
                out.append(node.target.id)
    # 去重保序
    seen = set()
    return ', '.join([n for n in out if not (n in seen or seen.add(n))])


def _split_names(names):
    s = names.strip().strip('()').replace('\\\n', ' ').replace('\n', ' ')
    return [t.strip() for t in s.split(',') if t.strip() and t.strip() != '*']


def generate_inits(plan):
    """把老的 __init__ 导出内容按新包分桶，写到新包的 __init__.py"""
    bucket = {}   # new_pkg -> {new_module: names}
    index = {}    # new_pkg -> {symbol: new_module}
    group_index = {}  # 新包 -> {symbol: new_module}（由同一个老包拆出来的所有符号）
    order = []

    def add(pkg, mod, names):
        bucket.setdefault(pkg, {})
        bucket[pkg][mod] = bucket[pkg].get(mod, '') + (' ' if bucket[pkg].get(mod) else '') + names
        if pkg not in order:
            order.append(pkg)
        # 记录符号 -> 模块，供后续拆分包级导入
        idx = index.setdefault(pkg, {})
        s = names.strip().strip('()').replace('\\\n', ' ').replace('\n', ' ')
        for tok in s.split(','):
            tok = tok.strip()
            if not tok or tok == '*':
                continue
            idx[tok.split(' as ')[0].strip()] = mod

    init_sources = [p for p in plan if p[4] == 'init']
    for src, dst, cur_old, cur_new, kind in init_sources:
        cur_pkg_new = os.path.dirname(cur_new.replace('.', '/'))
        # 这个老包的「整体导出表」：老包被拆到多个新包时，按老包名做一次兜底索引
        pkg_key = MAP.get(cur_old[len(OLD_MAIN) + 1:].replace('.', '/')) if cur_old != OLD_MAIN else None
        for old_tgt, names in parse_exports(cur_old, src):
            key = '' if old_tgt == OLD_MAIN else old_tgt[len(OLD_MAIN) + 1:]
            key_slash = key.replace('.', '/')
            if key_slash not in MAP:
                print('  !! 导出表未映射: %s' % key_slash)
                continue
            new_tgt = MAP[key_slash]
            if names.strip() == '*':
                src_mod_file = os.path.join(SRC_MAIN, key_slash + '.py')
                if os.path.isfile(src_mod_file):
                    names = _public_names(src_mod_file)
                else:
                    print('  !! 星号导入 대상是包，跳过: %s' % key_slash)
                    continue
            # 导出条目挂在「目标模块所在的包」上；目标本身就是包时挂到它的父包
            if os.path.isfile(os.path.join(SRC_MAIN, key_slash + '.py')):
                owner = os.path.dirname(new_tgt)
            else:  # 目标是子包
                owner = os.path.dirname(new_tgt) or new_tgt
            owner = owner or cur_pkg_new
            if to_mod(owner) == to_mod(new_tgt):   # from . import * 之类，跳过
                continue
            add(to_mod(owner), new_tgt, names)
            if pkg_key:
                g = group_index.setdefault(to_mod(pkg_key), {})
                for tok in _split_names(names):
                    g[tok.split(' as ')[0].strip()] = new_tgt

    # 子包 __init__ 一律用惰性 __getattr__，避免「导入一个子模块却拉起整包」造成的循环导入
    for pkg, mods in bucket.items():
        if pkg == 'widgets':
            continue
        lines = ['# coding: utf-8',
                 '"""%s —— 惰性导出（首次访问时按需导入，避免包级循环）"""' % pkg,
                 '',
                 '_EXPORTS = {']
        for mod_path in sorted(mods):
            tgt = to_mod(mod_path)
            for tok in _split_names(mods[mod_path]):
                base = tok.split(' as ')[0].strip()
                lines.append('    %r: %r,' % (base, rel_import(pkg, tgt, is_pkg=True)))
        lines += ['}',
                  '',
                  '__all__ = list(_EXPORTS)',
                  '',
                  '',
                  'def __getattr__(name):',
                  '    if name not in _EXPORTS:',
                  '        raise AttributeError("module %r has no attribute %r" % (__name__, name))',
                  '    import importlib',
                  '    mod = importlib.import_module(_EXPORTS[name], __package__)',
                  '    value = getattr(mod, name)',
                  '    globals()[name] = value',
                  '    return value',
                  '']
        write(os.path.join(DST, pkg.replace('.', os.sep), '__init__.py'), '\n'.join(lines))

    # widgets 聚合层：按老库的导入顺序显式导入，保证运行时行为与改造前一致
    pkg_order = ['widgets/feedback/dialog_box', 'widgets/feedback/acrylic',
                 'widgets/container/layout', 'widgets/settings',
                 'widgets/basic', 'widgets/container', 'widgets/feedback',
                 'widgets/nav', 'widgets/datetime', 'widgets/media']
    w = ['# coding: utf-8']
    for p in pkg_order:
        for mod_path in sorted(bucket.get(to_mod(p), {})):
            prefix = rel_import('widgets', to_mod(mod_path), is_pkg=True)
            w.append('from %s import %s' % (prefix, bucket[to_mod(p)][mod_path]))
    write(os.path.join(DST, 'widgets', '__init__.py'), '\n'.join(w) + '\n')

    # 顶层包
    top = ['# coding: utf-8',
           '"""',
           'pulseui',
           '======',
           '',
           'Pulse 的 PyQt5 控件库。',
           '',
           '作者：Eric Peng',
           '"""',
           '',
           '__version__ = "0.1.0"',
           '__author__ = "Eric Peng"',
           '',
           'from ._rc import resource',
           'from .core import *',
           'from .theme import *',
           'from .icons import *',
           'from .anim import *',
           'from .widgets import *',
           'from .window import *',
           '']
    write(os.path.join(DST, '__init__.py'), '\n'.join(top))
    print('顶层 __init__ 已写')

    # 包级导入拆分（避免 widgets.basic <-> feedback 这类包级循环）
    if os.environ.get('RESTRUCTURE_DEBUG'):
        print('group_index:', {k: len(v) for k, v in group_index.items()})
        print('core symbols:', sorted(group_index.get('core', {}))[:10])
    n = split_package_imports(index, group_index)
    print('包级导入拆分: %d 处文件' % n)


if __name__ == '__main__':
    main()
