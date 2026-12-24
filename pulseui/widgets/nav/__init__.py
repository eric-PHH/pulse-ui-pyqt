# coding: utf-8
"""widgets.nav —— 惰性导出（首次访问时按需导入，避免包级循环）"""

_EXPORTS = {
    'BreadcrumbBar': '.breadcrumb',
    'BreadcrumbItem': '.breadcrumb',
    'NavigationBarPushButton': '.navigation_bar',
    'NavigationBar': '.navigation_bar',
    'NavigationInterface': '.navigation_interface',
    'NavigationPanel': '.navigation_panel',
    'NavigationItemPosition': '.navigation_panel',
    'NavigationDisplayMode': '.navigation_panel',
    'NavigationWidget': '.navigation_widget',
    'NavigationPushButton': '.navigation_widget',
    'NavigationSeparator': '.navigation_widget',
    'NavigationToolButton': '.navigation_widget',
    'NavigationTreeWidget': '.navigation_widget',
    'NavigationTreeWidgetBase': '.navigation_widget',
    'NavigationAvatarWidget': '.navigation_widget',
    'NavigationItemHeader': '.navigation_widget',
    'NavigationUserCard': '.navigation_widget',
    'Pivot': '.pivot',
    'PivotItem': '.pivot',
    'SegmentedItem': '.segmented_widget',
    'SegmentedWidget': '.segmented_widget',
    'SegmentedToolItem': '.segmented_widget',
    'SegmentedToolWidget': '.segmented_widget',
    'SegmentedToggleToolItem': '.segmented_widget',
    'SegmentedToggleToolWidget': '.segmented_widget',
}

__all__ = list(_EXPORTS)


def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError("module %r has no attribute %r" % (__name__, name))
    import importlib
    mod = importlib.import_module(_EXPORTS[name], __package__)
    value = getattr(mod, name)
    globals()[name] = value
    return value
