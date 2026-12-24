# coding: utf-8
"""widgets.container.layout —— 惰性导出（首次访问时按需导入，避免包级循环）"""

_EXPORTS = {
    'ExpandLayout': '.expand_layout',
    'FlowLayout': '.flow_layout',
    'AdaptiveFlowLayout': '.flow_layout',
    'VBoxLayout': '.v_box_layout',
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
