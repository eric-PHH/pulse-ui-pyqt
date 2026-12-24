# coding: utf-8
"""widgets.feedback.dialog_box —— 惰性导出（首次访问时按需导入，避免包级循环）"""

_EXPORTS = {
    'ColorDialog': '.color_dialog',
    'Dialog': '.dialog',
    'MessageBox': '.dialog',
    'FolderListDialog': '.folder_list_dialog',
    'MaskDialogBase': '.mask_dialog_base',
    'MessageBoxBase': '.message_box_base',
    'MessageDialog': '.message_dialog',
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
