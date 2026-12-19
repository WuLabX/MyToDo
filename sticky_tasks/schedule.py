"""Local calendar values are stored as one or two ISO strings at the selected precision."""
from PySide6.QtCore import QDateTime, QLocale, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateTimeEdit, QDialog, QDialogButtonBox,
    QFormLayout, QLabel,
)
from .i18n import get_language

FORMATS = ("yyyy", "yyyy-MM", "yyyy-MM-dd", "yyyy-MM-dd HH", "yyyy-MM-dd HH:mm")


class ScheduleDialog(QDialog):
    preview = Signal(list)

    def __init__(self, schedule, parent=None):
        super().__init__(parent)
        zh = get_language() == "zh"
        self.setWindowTitle("清单时间" if zh else "Schedule")
        self.setStyleSheet("""
            QLabel {color: palette(window-text); font-size: 13px;}
            QPushButton {
                background: palette(button); color: palette(button-text);
                border: 1px solid palette(mid); border-radius: 5px;
                padding: 6px 12px; min-width: 42px;
            }
            QPushButton:hover {border-color: #3974cb;}
            QPushButton#saveSchedule {background: #2266c6; color: white; border-color: #2266c6;}
            QPushButton:pressed {background: #174c96; color: white;}
        """)
        self.setLocale(QLocale("zh_CN" if zh else "en_US"))
        layout = QFormLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(12)
        self.precision = QComboBox()
        self.precision.addItems(["年", "月", "日", "小时", "分钟"] if zh else
                                ["Year", "Month", "Day", "Hour", "Minute"])
        self.interval = QCheckBox("时间段" if zh else "Date range")
        self.start = QDateTimeEdit(QDateTime.currentDateTime())
        self.end = QDateTimeEdit(self.start.dateTime().addSecs(3600))
        layout.addRow("精度" if zh else "Precision", self.precision)
        layout.addRow("开始" if zh else "Start", self.start)
        layout.addRow(self.interval)
        layout.addRow("结束" if zh else "End", self.end)
        self.error = QLabel("结束时间不能早于开始时间" if zh else "End cannot precede start")
        self.error.setStyleSheet("color: #c44")
        self.error.hide()
        layout.addRow(self.error)
        buttons = QDialogButtonBox()
        buttons.addButton("清除" if zh else "Clear", QDialogButtonBox.ButtonRole.ResetRole).clicked.connect(self.clear)
        buttons.addButton("取消" if zh else "Cancel", QDialogButtonBox.ButtonRole.RejectRole)
        self.save_button = buttons.addButton("保存" if zh else "Save", QDialogButtonBox.ButtonRole.AcceptRole)
        self.save_button.setObjectName("saveSchedule")
        for button in buttons.buttons():
            button.setAutoDefault(False)
        self.save_button.setDefault(True)
        self.start.setFocus()
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        self.schedule = schedule
        index = 2
        if schedule:
            index = next(i for i, fmt in enumerate(FORMATS) if len(fmt) == len(schedule[0]))
            for edit, value in zip((self.start, self.end), schedule):
                edit.setDateTime(QDateTime.fromString(value, FORMATS[index]))
            self.interval.setChecked(len(schedule) == 2)
        self.precision.setCurrentIndex(index)
        self.precision.currentIndexChanged.connect(self.update_format)
        self.interval.toggled.connect(self.update_format)
        self.start.dateTimeChanged.connect(self.advance_end)
        self.update_format()
        self.advance_end()
        for signal in (self.start.dateTimeChanged, self.end.dateTimeChanged,
                       self.interval.toggled, self.precision.currentIndexChanged):
            signal.connect(self._preview)

    def _preview(self):
        values = self._values()
        self.error.setVisible(values[-1] < values[0])
        if values[-1] >= values[0]:
            self.preview.emit(values)

    def advance_end(self):
        if self.start.dateTime() > self.end.dateTime():
            self.end.setDateTime(self.start.dateTime())

    def update_format(self):
        index = self.precision.currentIndex()
        for edit in (self.start, self.end):
            edit.setDisplayFormat(FORMATS[index] + ("':00'" if index == 3 else ""))
            edit.setCalendarPopup(index >= 2)
        self.end.setEnabled(self.interval.isChecked())
        self.error.hide()

    def clear(self):
        self.schedule = None
        super().accept()

    def _values(self):
        fmt = FORMATS[self.precision.currentIndex()]
        values = [self.start.dateTime().toString(fmt)]
        if self.interval.isChecked():
            values.append(self.end.dateTime().toString(fmt))
        return values

    def accept(self):
        self.start.interpretText()
        self.end.interpretText()
        values = self._values()
        if values[-1] < values[0]:
            self.error.show()
            return
        self.schedule = values
        super().accept()
