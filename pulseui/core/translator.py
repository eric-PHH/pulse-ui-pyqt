# coding: utf-8
from PyQt5.QtCore import QTranslator, QLocale


class PulseTranslator(QTranslator):
    """ Translator of Pulse widgets """

    def __init__(self, locale: QLocale = None, parent=None):
        super().__init__(parent=parent)
        self.load(locale or QLocale())

    def load(self, locale: QLocale):
        """ load translation file """
        super().load(f":/pulseui/i18n/pulseui.{locale.name()}.qm")