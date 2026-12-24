# coding: utf-8
"""widgets.container —— 惰性导出（首次访问时按需导入，避免包级循环）"""

_EXPORTS = {
    'CardWidget': '.card_widget',
    'ElevatedCardWidget': '.card_widget',
    'SimpleCardWidget': '.card_widget',
    'HeaderCardWidget': '.card_widget',
    'CardGroupWidget': '.card_widget',
    'GroupHeaderCardWidget': '.card_widget',
    'CommandBar': '.command_bar',
    'CommandButton': '.command_bar',
    'CommandBarView': '.command_bar',
    'ListWidget': '.list_view',
    'ListView': '.list_view',
    'ListItemDelegate': '.list_view',
    'SingleDirectionScrollArea': '.scroll_area',
    'SmoothMode': '.scroll_area',
    'SmoothScrollArea': '.scroll_area',
    'ScrollArea': '.scroll_area',
    'ScrollBar': '.scroll_bar',
    'SmoothScrollBar': '.scroll_bar',
    'SmoothScrollDelegate': '.scroll_bar',
    'ScrollBarHandleDisplayMode': '.scroll_bar',
    'PopUpAniStackedWidget': '.stacked_widget',
    'OpacityAniStackedWidget': '.stacked_widget',
    'TransitionStackedWidget': '.stacked_widget',
    'EntranceTransitionStackedWidget': '.stacked_widget',
    'DrillInTransitionStackedWidget': '.stacked_widget',
    'TabBar': '.tab_view',
    'TabItem': '.tab_view',
    'TabCloseButtonDisplayMode': '.tab_view',
    'TabWidget': '.tab_view',
    'TableView': '.table_view',
    'TableWidget': '.table_view',
    'TableItemDelegate': '.table_view',
    'TreeWidget': '.tree_view',
    'TreeView': '.tree_view',
    'TreeItemDelegate': '.tree_view',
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
