# coding: utf-8
"""widgets.datetime —— 惰性导出（首次访问时按需导入，避免包级循环）"""

_EXPORTS = {
    'CalendarPicker': '.calendar_picker',
    'FastCalendarPicker': '.calendar_picker',
    'DatePickerBase': '.date_picker',
    'DatePicker': '.date_picker',
    'ZhDatePicker': '.date_picker',
    'PickerBase': '.picker_base',
    'PickerPanel': '.picker_base',
    'PickerColumnFormatter': '.picker_base',
    'TimePicker': '.time_picker',
    'AMTimePicker': '.time_picker',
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
