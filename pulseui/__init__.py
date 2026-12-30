# coding: utf-8
"""
pulseui
======

Pulse 的 PyQt5 控件库。

作者：Eric Peng
"""

__version__ = "0.3.4"
__author__ = "Eric Peng"

from ._rc import resource
from .core import *
from .theme import *
from .icons import *
from .anim import *
from .widgets import *
from .window import *
from .scaffold import (EXAMPLE as BLUEPRINT_EXAMPLE)
from .scaffold import (WIDGETS as BLUEPRINT_WIDGETS)
from .scaffold import (DockShell, MenuShell, ShellSurface, StudioShell, ToolBarShell,
                         ToolBarSurface, TrayShell)
from .scaffold import (HostShell, PanelShell, ShellFooter, ShellHeader)
from .scaffold import (build as buildFromBlueprint)
from .scaffold import (exportPython as exportBlueprintPython)
from .scaffold import (populate as populateBlueprint)
from .scaffold import (schema as blueprintSchema)
from .scaffold import (widgetSpecs as blueprintWidgetSpecs)

