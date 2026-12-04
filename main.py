from __future__ import annotations

import json
import os
import sys
import ctypes
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QTime, QTimer, Qt, QUrl, QSizeF
from PySide6.QtGui import QAction, QKeySequence, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QGraphicsScene,
    QGraphicsView,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
    QStyle,
    QToolButton,
    QVBoxLayout,
    QWidget,
)


APP_TITLE = "CIEBP Vision Player"


def configure_qt_runtime_paths() -> None:
    """Set Qt plugin paths for frozen distributions on other machines."""
    if not getattr(sys, "frozen", False):
        return

    exe_dir = Path(sys.executable).resolve().parent
    meipass = getattr(sys, "_MEIPASS", None)

    plugin_roots: list[Path] = [
        exe_dir / "_internal" / "PySide6" / "plugins",
        exe_dir / "_internal" / "PySide6" / "Qt" / "plugins",
        exe_dir / "PySide6" / "plugins",
        exe_dir / "PySide6" / "Qt" / "plugins",
    ]
    if meipass:
        plugin_roots.extend(
            [
                Path(meipass) / "PySide6" / "plugins",
                Path(meipass) / "PySide6" / "Qt" / "plugins",
            ]
        )

    for root in plugin_roots:
        if not root.exists():
            continue

        os.environ.setdefault("QT_PLUGIN_PATH", str(root))

        platforms = root / "platforms"
        if platforms.exists():
            os.environ.setdefault("QT_QPA_PLATFORM_PLUGIN_PATH", str(platforms))

        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(str(root))
                if platforms.exists():
                    os.add_dll_directory(str(platforms))
            except OSError:
                pass

        break


def show_startup_diagnostic(title: str, message: str) -> None:
    """Show a native Windows dialog for startup/runtime errors."""
    try:
        ctypes.windll.user32.MessageBoxW(None, message, title, 0x10)
    except Exception:
        print(f"{title}: {message}")


def check_runtime_requirements() -> bool:
    """Preflight checks to avoid opaque Qt platform plugin failures."""
    # Check common VC++ runtime DLLs required by Qt plugins.
    required_runtime_dlls = ["vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll"]
    missing_runtime = []
    for dll_name in required_runtime_dlls:
        try:
            ctypes.WinDLL(dll_name)
        except OSError:
            missing_runtime.append(dll_name)

    if missing_runtime:
        show_startup_diagnostic(
            "CIEBP Vision Player - Dependência ausente",
            "Não foi possível carregar componentes do Windows necessários para o player.\n\n"
            f"Arquivos ausentes: {', '.join(missing_runtime)}\n\n"
            "Instale o Microsoft Visual C++ Redistributable 2015-2022 (x64) e execute novamente.",
        )
        return False

    # Validate that the Qt Windows platform plugin is reachable.
    platform_path = os.environ.get("QT_QPA_PLATFORM_PLUGIN_PATH", "")
    if platform_path:
        qwindows_dll = Path(platform_path) / "qwindows.dll"
        if not qwindows_dll.exists():
            show_startup_diagnostic(
                "CIEBP Vision Player - Qt Platform",
                "O plugin Qt de plataforma do Windows não foi encontrado (qwindows.dll).\n\n"
                "Copie a pasta inteira de distribuição (dist/CIEBPVisionPlayer) e não apenas o .exe.",
            )
            return False

    return True


class SeekSlider(QSlider):
    """Seek slider that jumps to click position and drags smoothly."""

    def _value_from_x(self, x: float) -> int:
        if self.width() <= 0:
            return self.minimum()
        clamped = max(0.0, min(x, float(self.width())))
        span = self.maximum() - self.minimum()
        return int(self.minimum() + ((clamped / float(self.width())) * span))

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.button() == Qt.MouseButton.LeftButton:
            value = self._value_from_x(event.position().x())
            self.setValue(value)
            self.sliderMoved.emit(value)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.buttons() & Qt.MouseButton.LeftButton:
            value = self._value_from_x(event.position().x())
            self.setValue(value)
            self.sliderMoved.emit(value)
        super().mouseMoveEvent(event)


class VideoStage(QFrame):
    """Video container with animated CIEBP logo overlay."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("videoStage")
        self.setFrameShape(QFrame.StyledPanel)

        self.scene = QGraphicsScene(self)
        self.view = QGraphicsView(self.scene, self)
        self.view.setObjectName("videoView")
        self.view.setFrameShape(QFrame.Shape.NoFrame)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.video_item = QGraphicsVideoItem()
        self.video_item.setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        self.scene.addItem(self.video_item)

        self.logo_label = QLabel(self)
        self.logo_label.setObjectName("logoOverlay")
        self.logo_label.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.logo_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.logo_label.setScaledContents(True)
        self.logo_label.hide()

        self.clock_label = QLabel(self)
        self.clock_label.setObjectName("clockOverlay")
        self.clock_label.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.clock_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.clock_label.hide()

        self.sextou_label = QLabel("SEXTOU!", self)
        self.sextou_label.setObjectName("sextouOverlay")
        self.sextou_label.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.sextou_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.sextou_label.hide()

        self._logo_base_size = (240, 136)
        self._logo_corner = "top-right"
        self._logo_scale = 1.0
        self._logo_visible = True
        self._logo_source_pixmap: QPixmap | None = None
        self._clock_corner = "top-left"
        self._clock_font_px = 64
        self._clock_color = "#ffffff"
        self._clock_visible = True
        self._sextou_active = False
        self._sextou_flash_index = 0

        self.opacity_effect = QGraphicsOpacityEffect(self.logo_label)
        self.logo_label.setGraphicsEffect(self.opacity_effect)

        self.anim_timer = QTimer(self)
        self.anim_timer.setInterval(120)
        self.anim_timer.timeout.connect(self._animate_logo)

        self.clock_timer = QTimer(self)
        self.clock_timer.setInterval(1000)
        self.clock_timer.timeout.connect(self._update_clock)

        self.sextou_timer = QTimer(self)
        self.sextou_timer.setInterval(280)
        self.sextou_timer.timeout.connect(self._animate_sextou)

        self._sextou_styles = [
            """
            color: #fff7ed;
            background: rgba(239, 68, 68, 228);
            border: 3px solid #facc15;
            border-radius: 18px;
            padding: 8px 18px;
            font-family: 'Bahnschrift';
            font-size: 64px;
            font-weight: 900;
            """,
            """
            color: #ffffff;
            background: rgba(249, 115, 22, 228);
            border: 3px solid #22d3ee;
            border-radius: 18px;
            padding: 8px 18px;
            font-family: 'Bahnschrift';
            font-size: 64px;
            font-weight: 900;
            """,
            """
            color: #fefce8;
            background: rgba(217, 70, 239, 228);
            border: 3px solid #f59e0b;
            border-radius: 18px;
            padding: 8px 18px;
            font-family: 'Bahnschrift';
            font-size: 64px;
            font-weight: 900;
            """,
        ]

        self._refresh_sextou_style()
        self._refresh_clock_style()
        self._update_clock()
        self.clock_timer.start()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        self.view.setGeometry(self.rect())
        self.scene.setSceneRect(0, 0, self.width(), self.height())
        self.video_item.setSize(QSizeF(self.width(), self.height()))
        self.logo_label.raise_()
        self.clock_label.raise_()
        self.sextou_label.raise_()
        self._position_overlay(force=True)
        self._position_clock(force=True)
        self._position_sextou(force=True)

    def set_logo_corner(self, corner: str) -> None:
        valid = {"top-left", "top-center", "top-right", "bottom-left", "bottom-right"}
        if corner not in valid:
            corner = "top-right"
        self._logo_corner = corner
        self._position_overlay(force=True)

    def set_logo_scale(self, scale: float) -> None:
        self._logo_scale = max(0.6, min(scale, 2.4))
        self._refresh_logo_pixmap()
        self._position_overlay(force=True)

    def set_logo_visible(self, visible: bool) -> None:
        self._logo_visible = visible
        if not visible:
            self.logo_label.hide()
            self.anim_timer.stop()
            return

        if self._logo_source_pixmap is not None:
            self._refresh_logo_pixmap()
            self.logo_label.show()
            self.opacity_effect.setOpacity(1.0)
            self._position_overlay(force=True)
            self.anim_timer.start()

    def set_clock_corner(self, corner: str) -> None:
        valid = {"top-left", "top-center", "top-right", "bottom-left", "bottom-right"}
        if corner not in valid:
            corner = "top-left"
        self._clock_corner = corner
        self._position_clock(force=True)

    def set_clock_font_px(self, font_px: int) -> None:
        self._clock_font_px = max(28, min(font_px, 180))
        self._refresh_clock_style()
        self._position_clock(force=True)

    def set_clock_color(self, color_hex: str) -> None:
        if not color_hex:
            return
        self._clock_color = color_hex
        self._refresh_clock_style()

    def set_clock_visible(self, visible: bool) -> None:
        self._clock_visible = visible
        if not visible:
            self.clock_label.hide()
            return
        self._update_clock()
        self.clock_label.show()
        self.clock_label.raise_()
        self._position_clock(force=True)

    def set_logo(self, logo_path: Path | None) -> None:
        if logo_path is None or not logo_path.exists():
            self._logo_source_pixmap = None
            self.logo_label.hide()
            self.anim_timer.stop()
            return

        pixmap = QPixmap(str(logo_path))
        if pixmap.isNull():
            self._logo_source_pixmap = None
            self.logo_label.hide()
            self.anim_timer.stop()
            return

        self._logo_source_pixmap = pixmap
        self._refresh_logo_pixmap()
        self.set_logo_visible(self._logo_visible)

    def set_sextou_active(self, active: bool) -> None:
        self._sextou_active = active
        if not active:
            self.sextou_label.hide()
            self.sextou_timer.stop()
            return

        self._refresh_sextou_style()
        self.sextou_label.show()
        self.sextou_label.raise_()
        self._position_sextou(force=True)
        self.sextou_timer.start()

    def _refresh_logo_pixmap(self) -> None:
        if self._logo_source_pixmap is None:
            return
        scaled = self._logo_source_pixmap.scaled(
            int(self._logo_base_size[0] * self._logo_scale),
            int(self._logo_base_size[1] * self._logo_scale),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.logo_label.setPixmap(scaled)
        self.logo_label.resize(scaled.size())

    def _refresh_clock_style(self) -> None:
        self.clock_label.setStyleSheet(
            f"""
            color: {self._clock_color};
            background: rgba(15, 23, 42, 95);
            border: 1px solid rgba(255, 255, 255, 120);
            border-radius: 10px;
            padding: 2px 10px;
            font-family: 'Consolas';
            font-size: {self._clock_font_px}px;
            font-weight: 800;
            """
        )
        self.clock_label.adjustSize()

    def _refresh_sextou_style(self) -> None:
        style = self._sextou_styles[self._sextou_flash_index % len(self._sextou_styles)]
        self.sextou_label.setStyleSheet(style)
        self.sextou_label.adjustSize()

    def _update_clock(self) -> None:
        if not self._clock_visible:
            return
        self.clock_label.setText(QTime.currentTime().toString("HH:mm:ss"))
        self.clock_label.adjustSize()
        self.clock_label.show()
        self._position_clock(force=True)

    def _position_clock(self, force: bool = False) -> None:
        if self.clock_label.isHidden() and not force:
            return

        margin = 18
        if self._clock_corner == "top-left":
            x = margin
            y = margin
        elif self._clock_corner == "top-center":
            x = max(margin, (self.width() - self.clock_label.width()) // 2)
            y = margin
        elif self._clock_corner == "top-right":
            x = max(margin, self.width() - self.clock_label.width() - margin)
            y = margin
        elif self._clock_corner == "bottom-left":
            x = margin
            y = max(margin, self.height() - self.clock_label.height() - margin)
        else:
            x = max(margin, self.width() - self.clock_label.width() - margin)
            y = max(margin, self.height() - self.clock_label.height() - margin)

        self.clock_label.move(x, y)

    def _position_overlay(self, force: bool = False) -> None:
        if self.logo_label.isHidden() and not force:
            return

        margin = 16
        if self._logo_corner == "top-left":
            logo_x = margin
            logo_y = margin
        elif self._logo_corner == "top-center":
            logo_x = max(margin, (self.width() - self.logo_label.width()) // 2)
            logo_y = margin
        elif self._logo_corner == "top-right":
            logo_x = max(margin, self.width() - self.logo_label.width() - margin)
            logo_y = margin
        elif self._logo_corner == "bottom-left":
            logo_x = margin
            logo_y = max(margin, self.height() - self.logo_label.height() - margin)
        else:
            logo_x = max(margin, self.width() - self.logo_label.width() - margin)
            logo_y = max(margin, self.height() - self.logo_label.height() - margin)
        self.logo_label.move(logo_x, logo_y)

    def _position_sextou(self, force: bool = False) -> None:
        if self.sextou_label.isHidden() and not force:
            return

        center_x = max(12, (self.width() - self.sextou_label.width()) // 2)
        center_y = max(12, int(self.height() * 0.18))
        self.sextou_label.move(center_x, center_y)

    def _animate_logo(self) -> None:
        self.opacity_effect.setOpacity(1.0)
        self.logo_label.raise_()
        if self._clock_visible:
            self.clock_label.raise_()
        if self._sextou_active:
            self.sextou_label.raise_()
        self._position_overlay()

    def _animate_sextou(self) -> None:
        if not self._sextou_active:
            self.sextou_timer.stop()
            return

        self._sextou_flash_index = (self._sextou_flash_index + 1) % len(self._sextou_styles)
        self._refresh_sextou_style()
        self.sextou_label.show()
        self.sextou_label.raise_()
        self._position_sextou(force=True)


class PlayerWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1200, 760)
        self.setAcceptDrops(True)

        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.audio.setVolume(0.80)

        self.stage = VideoStage()
        self.player.setVideoOutput(self.stage.video_item)

        self.open_btn = QPushButton("Abrir vídeo")
        self.open_btn.setText("")
        self.open_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogOpenButton))
        self.open_btn.setToolTip("Abrir vídeo (Ctrl+O)")
        self.open_btn.setFixedSize(38, 30)

        self.video_only_btn = QPushButton("Somente vídeo")
        self.video_only_btn.setText("")
        self.video_only_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_TitleBarMaxButton))
        self.video_only_btn.setToolTip("Somente vídeo (F11)")
        self.video_only_btn.setFixedSize(38, 30)

        self.play_btn = QPushButton()
        self.play_btn.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
        self.play_btn.setToolTip("Play/Pause (Espaco)")
        self.play_btn.setFixedSize(38, 30)

        self.loop_btn = QPushButton("Loop Off")
        self.loop_btn.setObjectName("loopButton")
        self.loop_btn.setCheckable(True)
        self.loop_btn.setToolTip("Ativar/desativar loop")
        self.loop_btn.setFixedHeight(30)

        self.position_slider = SeekSlider(Qt.Orientation.Horizontal)
        self.position_slider.setRange(0, 0)

        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setObjectName("timeLabel")

        self.volume_btn = QToolButton()
        self.volume_btn.setObjectName("volumeButton")
        self.volume_btn.setText("Volume")
        self.volume_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

        self.volume_popup = QFrame(self, Qt.WindowType.Popup)
        self.volume_popup.setObjectName("volumePopup")
        volume_popup_layout = QVBoxLayout(self.volume_popup)
        volume_popup_layout.setContentsMargins(10, 10, 10, 8)
        volume_popup_layout.setSpacing(6)

        self.volume_value_label = QLabel("80%")
        self.volume_value_label.setObjectName("volumeValueLabel")
        self.volume_value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.volume_slider = QSlider(Qt.Orientation.Vertical)
        self.volume_slider.setObjectName("volumeSlider")
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        self.volume_slider.setFixedHeight(122)

        volume_popup_layout.addWidget(self.volume_value_label)
        volume_popup_layout.addWidget(self.volume_slider)

        self.speed_combo = QComboBox()
        self.speed_combo.setObjectName("speedCombo")
        self.speed_combo.addItems(["0.75x", "1.00x", "1.25x", "1.50x", "2.00x"])
        self.speed_combo.setCurrentText("1.00x")

        self.logo_corner_combo = QComboBox()
        self.logo_corner_combo.setObjectName("logoCornerCombo")
        self.logo_corner_combo.addItems(
            [
                "Logo: Sup Esq",
                "Logo: Centro Sup",
                "Logo: Sup Dir",
                "Logo: Inf Esq",
                "Logo: Inf Dir",
                "Logo: Oculto",
            ]
        )
        self.logo_corner_combo.setCurrentText("Logo: Sup Dir")
        self.logo_corner_combo.setFixedWidth(136)

        self.logo_size_combo = QComboBox()
        self.logo_size_combo.setObjectName("logoSizeCombo")
        self.logo_size_combo.addItems(["Logo 80%", "Logo 100%", "Logo 125%", "Logo 150%", "Logo 180%"])
        self.logo_size_combo.setCurrentText("Logo 100%")
        self.logo_size_combo.setFixedWidth(96)

        self.clock_corner_combo = QComboBox()
        self.clock_corner_combo.setObjectName("clockCornerCombo")
        self.clock_corner_combo.addItems(
            [
                "Hora: Sup Esq",
                "Hora: Centro Sup",
                "Hora: Sup Dir",
                "Hora: Inf Esq",
                "Hora: Inf Dir",
                "Hora: Oculto",
            ]
        )
        self.clock_corner_combo.setCurrentText("Hora: Sup Esq")
        self.clock_corner_combo.setFixedWidth(140)

        self.clock_size_combo = QComboBox()
        self.clock_size_combo.setObjectName("clockSizeCombo")
        self.clock_size_combo.addItems(
            ["Hora 40px", "Hora 56px", "Hora 64px", "Hora 80px", "Hora 96px", "Hora 112px", "Hora 128px"]
        )
        self.clock_size_combo.setCurrentText("Hora 64px")
        self.clock_size_combo.setFixedWidth(102)

        self.clock_color_combo = QComboBox()
        self.clock_color_combo.setObjectName("clockColorCombo")
        self.clock_color_combo.addItems(["Cor Branca", "Cor Amarela", "Cor Ciano", "Cor Verde", "Cor Vermelha", "Cor Preta"])
        self.clock_color_combo.setCurrentText("Cor Branca")
        self.clock_color_combo.setFixedWidth(108)

        self.recent_combo = QComboBox()
        self.recent_combo.setObjectName("recentCombo")
        self.recent_combo.setFixedWidth(200)

        self.theme_combo = QComboBox()
        self.theme_combo.setObjectName("themeCombo")
        self.theme_combo.addItems(["Tema: Claro", "Tema: Escuro"])
        self.theme_combo.setCurrentText("Tema: Claro")
        self.theme_combo.setFixedWidth(112)

        self.status_label = QLabel("Selecione um vídeo para começar")
        self.status_label.setObjectName("statusLabel")
        self.volume_label = QLabel("Volume")
        self.speed_label = QLabel("Velocidade")

        self.controls_panel: QFrame | None = None
        self._video_only_mode = False
        self._is_user_seeking = False
        self._loading_preferences = False
        self._preferences_ready = False
        self._loop_enabled = False
        self._recent_paths: list[Path] = []
        self._recent_store_path = Path(__file__).resolve().parent / "recent_media.json"
        self._prefs_store_path = Path(__file__).resolve().parent / "player_preferences.json"
        self._status_restore_timer = QTimer(self)
        self._status_restore_timer.setSingleShot(True)
        self._status_restore_timer.timeout.connect(self._restore_play_status)
        self._last_play_status = "Selecione um vídeo para começar"
        self._sextou_timer = QTimer(self)
        self._sextou_timer.setInterval(10000)
        self._sextou_timer.timeout.connect(self._update_sextou_overlay)

        self._build_ui()
        self._apply_styles()
        self._setup_actions()
        self._connect_signals()
        self._load_logo()
        self._load_recent_media()
        self._load_preferences()
        self._update_sextou_overlay()
        self._sextou_timer.start()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)

        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(6)

        main_layout.addWidget(self.stage, stretch=10)

        controls_panel = QFrame()
        controls_panel.setObjectName("controlsPanel")
        controls_panel.setFixedHeight(46)
        controls = QHBoxLayout(controls_panel)
        controls.setContentsMargins(8, 5, 8, 5)
        controls.setSpacing(6)
        controls.addWidget(self.recent_combo)
        controls.addWidget(self.open_btn)
        controls.addWidget(self.video_only_btn)
        controls.addWidget(self.play_btn)
        controls.addWidget(self.loop_btn)
        controls.addWidget(self.position_slider, stretch=6)
        controls.addWidget(self.time_label)
        controls.addWidget(self.volume_btn)
        controls.addWidget(self.speed_combo)
        controls.addWidget(self.theme_combo)
        controls.addWidget(self.logo_size_combo)
        controls.addWidget(self.logo_corner_combo)
        controls.addWidget(self.clock_size_combo)
        controls.addWidget(self.clock_color_combo)
        controls.addWidget(self.clock_corner_combo)

        self.controls_panel = controls_panel
        main_layout.addWidget(controls_panel)

        self.status_label.setFixedHeight(16)
        self.status_label.setContentsMargins(2, 0, 0, 0)
        main_layout.addWidget(self.status_label)

    def _apply_styles(self, dark: bool = False) -> None:
        if dark:
            style = """
            QMainWindow {
                background: #0b1220;
                color: #e2e8f0;
                font-family: "Bahnschrift";
            }
            #videoStage { background-color: #000000; border: 0px; border-radius: 4px; }
            #controlsPanel { background: #101a2d; border: 1px solid #25324a; border-radius: 8px; }
            #logoOverlay { background: rgba(10, 15, 26, 210); border: 2px solid rgba(255, 255, 255, 220); border-radius: 10px; padding: 7px; }
            QPushButton { background-color: #0f766e; color: #ffffff; border: none; border-radius: 7px; padding: 4px 8px; font-weight: 600; min-height: 22px; }
            QPushButton:hover { background-color: #0d9488; }
            QPushButton:pressed { background-color: #115e59; }
            QPushButton:focus { border: 2px solid #38bdf8; }
            #loopButton { min-width: 76px; }
            #loopButton:checked { background-color: #2563eb; }
            QSlider::groove:horizontal { height: 4px; background: #334155; border-radius: 2px; }
            QSlider::handle:horizontal { width: 11px; margin: -5px 0; background: #f59e0b; border-radius: 5px; }
            #volumeSlider::groove:vertical { width: 6px; background: #334155; border-radius: 3px; }
            #volumeSlider::sub-page:vertical { background: #f59e0b; border-radius: 3px; }
            #volumeSlider::handle:vertical { height: 12px; margin: 0 -3px; background: #22d3ee; border-radius: 6px; }
            QComboBox { background-color: #0f172a; border: 1px solid #334155; border-radius: 6px; padding: 2px 6px; min-height: 20px; color: #e2e8f0; }
            QComboBox QAbstractItemView { background: #0f172a; color: #e2e8f0; border: 1px solid #334155; selection-background-color: #22d3ee; selection-color: #0b1220; }
            QLabel { color: #e2e8f0; font-size: 11px; font-weight: 600; }
            #timeLabel { color: #f8fafc; min-width: 90px; }
            #statusLabel { color: #cbd5e1; font-size: 10px; }
            #volumeButton { background-color: #1e293b; color: #f8fafc; border: 1px solid #475569; border-radius: 6px; padding: 3px 8px; }
            #volumePopup { background: #0f172a; border: 1px solid #334155; border-radius: 10px; }
            #volumeValueLabel { color: #f8fafc; font-size: 11px; font-weight: 700; }
            #logoCornerCombo { background-color: #1d4ed8; color: #ffffff; border: 1px solid #7dd3fc; font-weight: 700; padding-right: 18px; }
            #logoCornerCombo:focus { border: 2px solid #22d3ee; }
            #themeCombo { background-color: #1e293b; color: #f8fafc; border: 1px solid #475569; }
            #logoSizeCombo { background-color: #1e293b; color: #f8fafc; border: 1px solid #475569; }
            #recentCombo { background-color: #1e293b; color: #f8fafc; border: 1px solid #475569; }
            #clockCornerCombo { background-color: #1e293b; color: #f8fafc; border: 1px solid #475569; }
            #clockSizeCombo { background-color: #1e293b; color: #f8fafc; border: 1px solid #475569; }
            #clockColorCombo { background-color: #1e293b; color: #f8fafc; border: 1px solid #475569; }
            """
        else:
            style = """
            QMainWindow {
                background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 1, stop: 0 #fef7ec, stop: 1 #e8f4f8);
                color: #17212b;
                font-family: "Bahnschrift";
            }
            #videoStage { background-color: #05070a; border: 0px; border-radius: 4px; }
            #controlsPanel { background: #f7fbfd; border: 1px solid #d5e2ea; border-radius: 8px; }
            #logoOverlay { background: rgba(15, 23, 42, 195); border: 2px solid rgba(255, 255, 255, 220); border-radius: 10px; padding: 7px; }
            QPushButton { background-color: #0f766e; color: #ffffff; border: none; border-radius: 7px; padding: 4px 8px; font-weight: 600; min-height: 22px; }
            QPushButton:hover { background-color: #0d9488; }
            QPushButton:pressed { background-color: #115e59; }
            QPushButton:focus { border: 2px solid #0b5ed7; }
            #loopButton { min-width: 76px; }
            #loopButton:checked { background-color: #2563eb; }
            QSlider::groove:horizontal { height: 4px; background: #d7e3ea; border-radius: 2px; }
            QSlider::handle:horizontal { width: 11px; margin: -5px 0; background: #ef8d22; border-radius: 5px; }
            #volumeSlider::groove:vertical { width: 6px; background: #d7e3ea; border-radius: 3px; }
            #volumeSlider::sub-page:vertical { background: #ef8d22; border-radius: 3px; }
            #volumeSlider::handle:vertical { height: 12px; margin: 0 -3px; background: #0284c7; border-radius: 6px; }
            QComboBox { background-color: #ffffff; border: 1px solid #c9d6de; border-radius: 6px; padding: 2px 6px; min-height: 20px; color: #0f172a; }
            QComboBox QAbstractItemView { background: #ffffff; color: #0f172a; border: 1px solid #c9d6de; selection-background-color: #bae6fd; selection-color: #0f172a; }
            QLabel { color: #0f172a; font-size: 11px; font-weight: 600; }
            #timeLabel { color: #1f2937; min-width: 90px; }
            #statusLabel { color: #243746; font-size: 10px; }
            #volumeButton { background-color: #ffffff; color: #0f172a; border: 1px solid #c9d6de; border-radius: 6px; padding: 3px 8px; }
            #volumePopup { background: #ffffff; border: 1px solid #c9d6de; border-radius: 10px; }
            #volumeValueLabel { color: #0f172a; font-size: 11px; font-weight: 700; }
            #logoCornerCombo { background-color: #f8fafc; color: #0f172a; border: 1px solid #0ea5e9; font-weight: 700; padding-right: 18px; }
            #logoCornerCombo:focus { border: 2px solid #0284c7; }
            #themeCombo { background-color: #ffffff; color: #0f172a; border: 1px solid #c9d6de; }
            #logoSizeCombo { background-color: #ffffff; color: #0f172a; border: 1px solid #c9d6de; }
            #recentCombo { background-color: #ffffff; color: #0f172a; border: 1px solid #c9d6de; }
            #clockCornerCombo { background-color: #ffffff; color: #0f172a; border: 1px solid #c9d6de; }
            #clockSizeCombo { background-color: #ffffff; color: #0f172a; border: 1px solid #c9d6de; }
            #clockColorCombo { background-color: #ffffff; color: #0f172a; border: 1px solid #c9d6de; }
            """

        self.setStyleSheet(style)

    def _setup_actions(self) -> None:
        open_action = QAction("Abrir", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self.open_video_dialog)
        self.addAction(open_action)

        toggle_action = QAction("PlayPause", self)
        toggle_action.setShortcut(QKeySequence(Qt.Key.Key_Space))
        toggle_action.triggered.connect(self.toggle_playback)
        self.addAction(toggle_action)

        full_video_action = QAction("SomenteVideo", self)
        full_video_action.setShortcut(QKeySequence(Qt.Key.Key_F11))
        full_video_action.triggered.connect(self.toggle_video_only_mode)
        self.addAction(full_video_action)

        esc_action = QAction("SairSomenteVideo", self)
        esc_action.setShortcut(QKeySequence(Qt.Key.Key_Escape))
        esc_action.triggered.connect(self._exit_video_only_mode)
        self.addAction(esc_action)

        corner_top_left = QAction("LogoTopLeft", self)
        corner_top_left.setShortcut(QKeySequence("Ctrl+1"))
        corner_top_left.triggered.connect(lambda: self._set_logo_corner("top-left"))
        self.addAction(corner_top_left)

        corner_top_right = QAction("LogoTopRight", self)
        corner_top_right.setShortcut(QKeySequence("Ctrl+2"))
        corner_top_right.triggered.connect(lambda: self._set_logo_corner("top-right"))
        self.addAction(corner_top_right)

        corner_top_center = QAction("LogoTopCenter", self)
        corner_top_center.setShortcut(QKeySequence("Ctrl+5"))
        corner_top_center.triggered.connect(lambda: self._set_logo_corner("top-center"))
        self.addAction(corner_top_center)

        corner_bottom_left = QAction("LogoBottomLeft", self)
        corner_bottom_left.setShortcut(QKeySequence("Ctrl+3"))
        corner_bottom_left.triggered.connect(lambda: self._set_logo_corner("bottom-left"))
        self.addAction(corner_bottom_left)

        corner_bottom_right = QAction("LogoBottomRight", self)
        corner_bottom_right.setShortcut(QKeySequence("Ctrl+4"))
        corner_bottom_right.triggered.connect(lambda: self._set_logo_corner("bottom-right"))
        self.addAction(corner_bottom_right)

        corner_hidden = QAction("LogoHidden", self)
        corner_hidden.setShortcut(QKeySequence("Ctrl+0"))
        corner_hidden.triggered.connect(lambda: self._set_logo_corner("hidden"))
        self.addAction(corner_hidden)

    def _connect_signals(self) -> None:
        self.open_btn.clicked.connect(self.open_video_dialog)
        self.video_only_btn.clicked.connect(self.toggle_video_only_mode)
        self.play_btn.clicked.connect(self.toggle_playback)
        self.loop_btn.toggled.connect(self._on_loop_toggled)
        self.volume_btn.clicked.connect(self._toggle_volume_popup)

        self.player.playbackStateChanged.connect(self._on_playback_state_changed)
        self.player.positionChanged.connect(self._on_position_changed)
        self.player.durationChanged.connect(self._on_duration_changed)
        self.player.mediaStatusChanged.connect(self._on_media_status_changed)

        self.position_slider.sliderPressed.connect(self._on_seek_pressed)
        self.position_slider.sliderMoved.connect(self._on_seek_moved)
        self.position_slider.sliderReleased.connect(self._on_seek_released)
        self.volume_slider.valueChanged.connect(self._on_volume_changed)
        self.speed_combo.currentTextChanged.connect(self._on_speed_changed)
        self.logo_corner_combo.currentTextChanged.connect(self._on_logo_corner_changed)
        self.theme_combo.currentTextChanged.connect(self._on_theme_changed)
        self.logo_size_combo.currentTextChanged.connect(self._on_logo_size_changed)
        self.clock_corner_combo.currentTextChanged.connect(self._on_clock_corner_changed)
        self.clock_size_combo.currentTextChanged.connect(self._on_clock_size_changed)
        self.clock_color_combo.currentTextChanged.connect(self._on_clock_color_changed)
        self.recent_combo.currentIndexChanged.connect(self._on_recent_selected)

    def _load_logo(self) -> None:
        logo_path = self._find_logo()
        self.stage.set_logo(logo_path)
        self._set_logo_corner("top-right")
        self._set_clock_corner("top-left")
        self._set_clock_size("Hora 64px")
        self._set_clock_color("Cor Branca")
        if logo_path is None:
            self._set_play_status("Logo não encontrado em imagens/. O vídeo continua funcionando sem overlay.")
        else:
            self._set_play_status(f"Logo no vídeo: {logo_path.name} | Use os seletores para canto, tamanho e cor")

    def _load_recent_media(self) -> None:
        self._recent_paths = []
        if self._recent_store_path.exists():
            try:
                data = json.loads(self._recent_store_path.read_text(encoding="utf-8"))
                for item in data:
                    p = Path(item)
                    if p.exists() and p.is_file():
                        self._recent_paths.append(p)
            except Exception:
                self._recent_paths = []

        self._refresh_recent_combo()

    def _save_recent_media(self) -> None:
        data = [str(p) for p in self._recent_paths[:12]]
        self._recent_store_path.write_text(json.dumps(data, ensure_ascii=True, indent=2), encoding="utf-8")

    def _load_preferences(self) -> None:
        prefs: dict = {}
        if self._prefs_store_path.exists():
            try:
                loaded = json.loads(self._prefs_store_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    prefs = loaded
            except Exception:
                prefs = {}

        self._loading_preferences = True
        try:
            theme = prefs.get("theme")
            if isinstance(theme, str) and theme in ["Tema: Claro", "Tema: Escuro"]:
                self.theme_combo.setCurrentText(theme)

            logo_size = prefs.get("logo_size")
            if isinstance(logo_size, str) and logo_size in [
                "Logo 80%",
                "Logo 100%",
                "Logo 125%",
                "Logo 150%",
                "Logo 180%",
            ]:
                self.logo_size_combo.setCurrentText(logo_size)

            logo_corner = prefs.get("logo_corner")
            valid_corners = [
                "Logo: Sup Esq",
                "Logo: Centro Sup",
                "Logo: Sup Dir",
                "Logo: Inf Esq",
                "Logo: Inf Dir",
                "Logo: Oculto",
            ]
            if isinstance(logo_corner, str) and logo_corner in valid_corners:
                self.logo_corner_combo.setCurrentText(logo_corner)

            clock_corner = prefs.get("clock_corner")
            valid_clock_corners = [
                "Hora: Sup Esq",
                "Hora: Centro Sup",
                "Hora: Sup Dir",
                "Hora: Inf Esq",
                "Hora: Inf Dir",
                "Hora: Oculto",
            ]
            if isinstance(clock_corner, str) and clock_corner in valid_clock_corners:
                self.clock_corner_combo.setCurrentText(clock_corner)

            clock_size = prefs.get("clock_size")
            valid_clock_sizes = [
                "Hora 40px",
                "Hora 56px",
                "Hora 64px",
                "Hora 80px",
                "Hora 96px",
                "Hora 112px",
                "Hora 128px",
            ]
            if isinstance(clock_size, str) and clock_size in valid_clock_sizes:
                self.clock_size_combo.setCurrentText(clock_size)

            clock_color = prefs.get("clock_color")
            valid_clock_colors = ["Cor Branca", "Cor Amarela", "Cor Ciano", "Cor Verde", "Cor Vermelha", "Cor Preta"]
            if isinstance(clock_color, str) and clock_color in valid_clock_colors:
                self.clock_color_combo.setCurrentText(clock_color)

            speed = prefs.get("speed")
            if isinstance(speed, str) and speed in ["0.75x", "1.00x", "1.25x", "1.50x", "2.00x"]:
                self.speed_combo.setCurrentText(speed)

            loop_enabled = prefs.get("loop_enabled")
            if isinstance(loop_enabled, bool):
                self.loop_btn.setChecked(loop_enabled)

            volume = prefs.get("volume")
            if isinstance(volume, int):
                self.volume_slider.setValue(max(0, min(100, volume)))
        finally:
            self._loading_preferences = False

        self._preferences_ready = True
        self._save_preferences()

    def _save_preferences(self) -> None:
        if self._loading_preferences or not self._preferences_ready:
            return

        data = {
            "theme": self.theme_combo.currentText(),
            "logo_size": self.logo_size_combo.currentText(),
            "logo_corner": self.logo_corner_combo.currentText(),
            "clock_corner": self.clock_corner_combo.currentText(),
            "clock_size": self.clock_size_combo.currentText(),
            "clock_color": self.clock_color_combo.currentText(),
            "speed": self.speed_combo.currentText(),
            "volume": int(self.volume_slider.value()),
            "loop_enabled": bool(self.loop_btn.isChecked()),
        }
        self._prefs_store_path.write_text(json.dumps(data, ensure_ascii=True, indent=2), encoding="utf-8")
        self._show_preferences_saved()

    def _refresh_recent_combo(self) -> None:
        self.recent_combo.blockSignals(True)
        self.recent_combo.clear()
        self.recent_combo.addItem("Recentes")
        for path in self._recent_paths:
            self.recent_combo.addItem(path.name)
        self.recent_combo.setCurrentIndex(0)
        self.recent_combo.blockSignals(False)

    def _add_recent_media(self, path: Path) -> None:
        path = path.resolve()
        self._recent_paths = [p for p in self._recent_paths if p != path]
        self._recent_paths.insert(0, path)
        self._recent_paths = self._recent_paths[:12]
        self._refresh_recent_combo()
        self._save_recent_media()

    def _find_logo(self) -> Path | None:
        images_dir = Path(__file__).resolve().parent / "imagens"
        if not images_dir.exists():
            return None

        preferred_names = [
            "Logo-colorido.png",
            "logo-colorido.png",
            "logo.png",
            "ciebp.png",
        ]
        for name in preferred_names:
            candidate = images_dir / name
            if candidate.exists():
                return candidate

        image_files = sorted(
            [p for p in images_dir.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
        )
        return image_files[0] if image_files else None

    def open_video_dialog(self) -> None:
        initial_dir = str(Path.home())
        if self._recent_paths:
            initial_dir = str(self._recent_paths[0].parent)

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Escolha um vídeo",
            initial_dir,
            "Vídeos (*.mp4 *.mkv *.avi *.mov *.webm *.wmv)",
        )
        if file_path:
            self.load_video(Path(file_path))

    def load_video(self, path: Path) -> None:
        if not path.exists():
            QMessageBox.warning(self, APP_TITLE, "Arquivo não encontrado.")
            return

        media = QUrl.fromLocalFile(str(path.resolve()))
        self.player.setSource(media)
        self.player.play()
        self._add_recent_media(path)
        self._set_play_status(f"Reproduzindo: {path.name}")

    def toggle_playback(self) -> None:
        if self.player.source().isEmpty():
            QMessageBox.information(self, APP_TITLE, "Abra um vídeo para iniciar a reprodução.")
            return

        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def _on_playback_state_changed(self, state: QMediaPlayer.PlaybackState) -> None:
        icon = (
            QStyle.StandardPixmap.SP_MediaPause
            if state == QMediaPlayer.PlaybackState.PlayingState
            else QStyle.StandardPixmap.SP_MediaPlay
        )
        self.play_btn.setIcon(self.style().standardIcon(icon))

    def _on_duration_changed(self, duration: int) -> None:
        self.position_slider.setRange(0, duration)
        self.position_slider.setSingleStep(1500)
        self.position_slider.setPageStep(5000)
        self._update_time_label(self.player.position(), duration)

    def _on_position_changed(self, position: int) -> None:
        if not self._is_user_seeking:
            self.position_slider.setValue(position)
            self._update_time_label(position, self.player.duration())
        else:
            self._update_time_label(self.position_slider.value(), self.player.duration())

    def _on_media_status_changed(self, status) -> None:
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            if self._loop_enabled:
                self.player.setPosition(0)
                self.player.play()
                self._set_play_status("Loop ativo: reiniciando")
            else:
                self._set_play_status("Fim da reprodução")

    def _on_volume_changed(self, value: int) -> None:
        self.audio.setVolume(value / 100)
        self.volume_value_label.setText(f"{value}%")
        self._save_preferences()

    def _on_loop_toggled(self, checked: bool) -> None:
        self._loop_enabled = checked
        self.loop_btn.setText("Loop On" if checked else "Loop Off")
        self.loop_btn.setToolTip("Loop ativado" if checked else "Loop desativado")
        self._save_preferences()

    def _toggle_volume_popup(self) -> None:
        if self.volume_popup.isVisible():
            self.volume_popup.hide()
            return

        btn_global = self.volume_btn.mapToGlobal(self.volume_btn.rect().topLeft())
        x = btn_global.x() + max(0, (self.volume_btn.width() - self.volume_popup.sizeHint().width()) // 2)
        y = btn_global.y() - self.volume_popup.sizeHint().height() - 6
        self.volume_popup.move(x, y)
        self.volume_popup.show()

    def _on_speed_changed(self, value: str) -> None:
        try:
            rate = float(value.replace("x", ""))
        except ValueError:
            rate = 1.0
        self.player.setPlaybackRate(rate)
        self._save_preferences()

    def _on_seek_pressed(self) -> None:
        self._is_user_seeking = True

    def _on_seek_moved(self, value: int) -> None:
        self._update_time_label(value, self.player.duration())

    def _on_seek_released(self) -> None:
        target = self.position_slider.value()
        self.player.setPosition(target)
        self._is_user_seeking = False
        self._update_time_label(target, self.player.duration())

    def _on_theme_changed(self, text: str) -> None:
        self._apply_styles(dark=(text == "Tema: Escuro"))
        self._save_preferences()

    def _on_recent_selected(self, index: int) -> None:
        if index <= 0:
            return

        chosen = index - 1
        if 0 <= chosen < len(self._recent_paths):
            self.load_video(self._recent_paths[chosen])

    def _on_logo_corner_changed(self, text: str) -> None:
        mapping = {
            "Logo: Sup Esq": "top-left",
            "Logo: Centro Sup": "top-center",
            "Logo: Sup Dir": "top-right",
            "Logo: Inf Esq": "bottom-left",
            "Logo: Inf Dir": "bottom-right",
            "Logo: Oculto": "hidden",
        }
        self._set_logo_corner(mapping.get(text, "top-right"))

    def _on_logo_size_changed(self, text: str) -> None:
        mapping = {
            "Logo 80%": 0.8,
            "Logo 100%": 1.0,
            "Logo 125%": 1.25,
            "Logo 150%": 1.5,
            "Logo 180%": 1.8,
        }
        self.stage.set_logo_scale(mapping.get(text, 1.0))
        self._save_preferences()

    def _on_clock_corner_changed(self, text: str) -> None:
        self._set_clock_corner(text)

    def _on_clock_size_changed(self, text: str) -> None:
        self._set_clock_size(text)

    def _on_clock_color_changed(self, text: str) -> None:
        self._set_clock_color(text)

    def _set_clock_corner(self, text: str) -> None:
        mapping = {
            "Hora: Sup Esq": "top-left",
            "Hora: Centro Sup": "top-center",
            "Hora: Sup Dir": "top-right",
            "Hora: Inf Esq": "bottom-left",
            "Hora: Inf Dir": "bottom-right",
            "Hora: Oculto": "hidden",
        }
        corner = mapping.get(text, "top-left")
        if corner == "hidden":
            self.stage.set_clock_visible(False)
        else:
            self.stage.set_clock_visible(True)
            self.stage.set_clock_corner(corner)
        self._save_preferences()

    def _set_clock_size(self, text: str) -> None:
        mapping = {
            "Hora 40px": 40,
            "Hora 56px": 56,
            "Hora 64px": 64,
            "Hora 80px": 80,
            "Hora 96px": 96,
            "Hora 112px": 112,
            "Hora 128px": 128,
        }
        self.stage.set_clock_font_px(mapping.get(text, 64))
        self._save_preferences()

    def _set_clock_color(self, text: str) -> None:
        mapping = {
            "Cor Branca": "#ffffff",
            "Cor Amarela": "#fde047",
            "Cor Ciano": "#22d3ee",
            "Cor Verde": "#22c55e",
            "Cor Vermelha": "#ef4444",
            "Cor Preta": "#0f172a",
        }
        self.stage.set_clock_color(mapping.get(text, "#ffffff"))
        self._save_preferences()

    def _set_logo_corner(self, corner: str) -> None:
        if corner == "hidden":
            self.stage.set_logo_visible(False)
        else:
            self.stage.set_logo_visible(True)
            self.stage.set_logo_corner(corner)

        label_by_corner = {
            "top-left": "Logo: Sup Esq",
            "top-center": "Logo: Centro Sup",
            "top-right": "Logo: Sup Dir",
            "bottom-left": "Logo: Inf Esq",
            "bottom-right": "Logo: Inf Dir",
            "hidden": "Logo: Oculto",
        }
        label = label_by_corner.get(corner, "Logo: Sup Dir")
        if self.logo_corner_combo.currentText() != label:
            self.logo_corner_combo.blockSignals(True)
            self.logo_corner_combo.setCurrentText(label)
            self.logo_corner_combo.blockSignals(False)

        self._save_preferences()

    def _set_play_status(self, text: str) -> None:
        self._last_play_status = text
        self.status_label.setText(text)

    def _restore_play_status(self) -> None:
        self.status_label.setText(self._last_play_status)

    def _show_preferences_saved(self) -> None:
        if self._loading_preferences or not self._preferences_ready:
            return
        self.status_label.setText(f"{self._last_play_status} | Preferências salvas")
        self._status_restore_timer.start(1500)

    def _update_sextou_overlay(self) -> None:
        now = datetime.now()
        is_friday = now.weekday() == 4
        in_window = now.hour == 16 and now.minute >= 45
        should_show = is_friday and in_window
        self.stage.set_sextou_active(should_show)

    def toggle_video_only_mode(self) -> None:
        if self._video_only_mode:
            self._exit_video_only_mode()
            return

        self._video_only_mode = True
        self.showFullScreen()
        if self.controls_panel is not None:
            self.controls_panel.hide()
        self.status_label.hide()

    def _exit_video_only_mode(self) -> None:
        if not self._video_only_mode:
            return

        self._video_only_mode = False
        self.showNormal()
        if self.controls_panel is not None:
            self.controls_panel.show()
        self.status_label.show()

    def _update_time_label(self, position_ms: int, duration_ms: int) -> None:
        self.time_label.setText(f"{self._fmt_ms(position_ms)} / {self._fmt_ms(duration_ms)}")

    @staticmethod
    def _fmt_ms(value: int) -> str:
        if value <= 0:
            return "00:00"
        seconds = value // 1000
        minutes, sec = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours:02}:{minutes:02}:{sec:02}"
        return f"{minutes:02}:{sec:02}"

    def dragEnterEvent(self, event) -> None:  # noqa: N802 - Qt naming
        urls = event.mimeData().urls()
        if urls and any(url.isLocalFile() for url in urls):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:  # noqa: N802 - Qt naming
        for url in event.mimeData().urls():
            if url.isLocalFile():
                self.load_video(Path(url.toLocalFile()))
                event.acceptProposedAction()
                return
        event.ignore()


def main() -> None:
    configure_qt_runtime_paths()
    if not check_runtime_requirements():
        return

    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)

    window = PlayerWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
