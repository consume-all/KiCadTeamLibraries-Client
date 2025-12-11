from __future__ import annotations
from typing import Optional, Dict

from PySide6.QtCore import Qt, QTimer, QPoint, Signal, Slot, QThread, QObject, QEvent
from PySide6.QtGui import QGuiApplication, QCursor
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QFrame, QApplication, QHBoxLayout

from ..config.models import OverlaySettings

from ..infrastructure.system.settings_opener import open_settings_in_editor

class Overlay(QWidget):
    """
    Always-on-top HUD overlay that stays off the taskbar (Qt.Tool)

    Public API (thread-safe):
      - show_overlay(info: Optional[Dict] = None, pos: Optional[QPoint] = None)
      - hide_overlay()
    """

    # Internal signals to marshal calls to the GUI thread
    _sig_show = Signal(object, object)   # (info: Optional[Dict], pos: Optional[QPoint])
    _sig_hide = Signal()

    def __init__(self, settings: OverlaySettings):
        super().__init__(None)

        # Settings
        if not isinstance(settings, OverlaySettings):
            raise ValueError("'settings' must be of type 'UiSettings'")
        self._settings = settings
        self._enabled = settings.enabled

        # Drag state
        self._drag_active = False
        self._drag_offset = QPoint(0, 0)

        # Window flags: topmost, not in taskbar, frameless (we add manual dragging)
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        # Minimal UI card
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self._card = QFrame(self)
        self._card.setObjectName("hud")
        self._card.setStyleSheet("""
            #hud {
                background: rgba(20, 20, 20, 210);
                color:#FFFFFF;
                border:1px solid #555;
                border-radius:8px;
            }
            QLabel#title {
                font-size:12pt;
                font-weight:600;
                padding:4px 10px 4px 10px;
                color: #FFFFFF
            }
            QPushButton#settings_button {
                min-width: 20px;
                max-width: 20px;
                min-height: 20px;
                max-height: 20px;
                padding: 0;
                margin: 3px 0 0 0;
                border-radius: 10px;
                background: transparent;
                color: #FFFFFF;
                border: 1px solid #555;
            }
            QPushButton#settings_button:hover {
                background: rgba(255, 255, 255, 25);
            }
        """)

        inner = QVBoxLayout(self._card)
        inner.setContentsMargins(4, 8, 4, 8)

        # --- Header Row: Title + Settings Button ---
        header = QWidget(self._card)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(8, 4, 8, 4)
        header_layout.setSpacing(6)

        self._title = QLabel("KiCad Team Libraries", header)
        self._title.setObjectName("title")

        self._btn_settings = QPushButton("⚙", header)
        self._btn_settings.setObjectName("settings_button")
        self._btn_settings.setToolTip("Settings")
        self._btn_settings.setFixedSize(20, 20)
        self._btn_settings.clicked.connect(self._on_settings_clicked)

        header_layout.addWidget(self._title, alignment = Qt.AlignmentFlag.AlignHCenter)
        header_layout.addStretch(1)
        header_layout.addWidget(self._btn_settings, alignment = Qt.AlignmentFlag.AlignHCenter)

        inner.addWidget(header)
        inner.addStretch()
        # --- END OF HEADER ROW ---

        outer.addWidget(self._card)
        self._update_size()

        # Thread-safe wiring: ensure UI ops run on GUI thread
        self._sig_show.connect(self._show_impl, Qt.QueuedConnection)
        self._sig_hide.connect(self._hide_impl, Qt.QueuedConnection)

        # Accept mouse events on both the frame and the top-level for dragging
        self._card.installEventFilter(self)
        self.installEventFilter(self)

    # ---------- public API (thread-safe entry points) ----------
    def show_overlay(self, info: Optional[Dict] = None, pos: Optional[QPoint] = None) -> None:
        """Thread-safe: may be called from any thread."""
        if not self._enabled:
            return
        if self._on_gui_thread():
            self._show_impl(info, pos)
        else:
            self._sig_show.emit(info, pos)

    def hide_overlay(self) -> None:
        """Thread-safe: may be called from any thread."""
        if not self._settings.allow_hide:
            return
        if self._on_gui_thread():
            self._hide_impl()
        else:
            self._sig_hide.emit()

    # ---------- helpers ----------
    def _update_size(self) -> None:
        card_layout = self._card.layout()
        if card_layout is None:
            return

        card_layout.invalidate()
        hint = card_layout.sizeHint()

        width = 230
        height = hint.height()

        self.setFixedSize(width, height)

    def _on_gui_thread(self) -> bool:
        app = QGuiApplication.instance() or QApplication.instance()
        return QThread.currentThread() == app.thread() if app else True

    def _nudge_front(self) -> None:
        # re-raise shortly after show to combat z-order weirdness on Windows
        try:
            self.raise_()
        except Exception:
            pass

    @Slot(object, object)
    def _show_impl(self, info: Optional[Dict], pos: Optional[QPoint]) -> None:
        # update content
        if info:
            title = info.get("title") or "KiCad Team Libraries"
        else:
            title = "KiCad Team Libraries"
        self._title.setText(title)

        # Find starting position
        if pos is not None:
            target = pos
        else:
            c = QCursor.pos()
            target = QPoint(c.x() + 16, c.y() + 16)

        # Clamp to active screen
        screen = QGuiApplication.screenAt(target) or QGuiApplication.primaryScreen()
        g = screen.availableGeometry()
        w, h = self.width(), self.height()
        x = max(g.left(), min(target.x(), g.right() - w))
        y = max(g.top(),  min(target.y(), g.bottom() - h))
        self.move(QPoint(x, y))

        # Re-apply flags every show path (z-order & click-through)
        flags = Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)

        # Show & nudge front
        # self._body.setGeometry(self.rect())
        self.show()
        self.raise_()
        QTimer.singleShot(0, self._nudge_front)

    @Slot()
    def _hide_impl(self) -> None:
        self.hide()

    @Slot()
    def _on_settings_clicked(self) -> None:
        open_settings_in_editor()

# ---------- Qt overrides ----------
    def eventFilter(self, obj: QObject, ev: QEvent) -> bool:
        if ev.type() == QEvent.MouseButtonPress and ev.buttons() & Qt.LeftButton:
            # Begin drag: capture offset between cursor and window top-left
            global_pos = ev.globalPosition().toPoint() if hasattr(ev, 'globalPosition') else QCursor.pos()
            self._drag_active = True
            self._drag_offset = global_pos - self.frameGeometry().topLeft()
            return True

        if ev.type() == QEvent.MouseMove and self._drag_active:
            global_pos = ev.globalPosition().toPoint() if hasattr(ev, 'globalPosition') else QCursor.pos()
            new_top_left = global_pos - self._drag_offset
            self.move(new_top_left)
            return True

        if ev.type() == QEvent.MouseButtonRelease and self._drag_active:
            self._drag_active = False
            return True

        return super().eventFilter(obj, ev)
