#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
米孜桌寵 (Mizu Desktop Pet) - 鏟屎官的專屬溫柔桌寵
=============================================================================
Designed for Windows (also compatible with macOS and Linux)
Features:
- Fixed pet size (220x170 fixed canvas, constant body scale, ground aligned)
- 10-Minute note cooldown: Delivers a sweet note once every 10 minutes
- Multiple clear ways to exit:
  * Click the red [X] button that appears on hover
  * Press ESC or Ctrl+Q
  * Right-click menu -> "❌ 完全退出程式 (Exit Mizu)"
  * Double-click "關閉米孜.bat"
- Sweet gentle personality: calls user "鏟屎官", purrs, snuggles, never scary
- Local hearts & Zzz rendered strictly beside Mizu
- Dedicated Cozy Cushion (休息坐墊):
  * Draggable, defaults to screen bottom-right
  * Mizu walks to cushion and sleeps for 5 minutes (300s)
  * Right-click cushion to inspect and configure roaming boundaries (Full / Bottom Half / Near Cushion)
  * Visual semi-transparent boundary indicator
=============================================================================
"""

import sys
import os
import time
import json
import random
import math
from pathlib import Path

# Try importing PyQt6 first, fallback to PyQt5
try:
    from PyQt6.QtCore import Qt, QTimer, QPoint, QRect, QSize, pyqtSignal, QUrl
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QLabel, QMenu, QSystemTrayIcon, QMessageBox
    )
    from PyQt6.QtGui import (
        QPixmap, QCursor, QIcon, QAction, QPainter, QColor, QFont, QPen, QBrush
    )
    from PyQt6.QtMultimedia import QSoundEffect
    PYQT_VERSION = 6
except ImportError:
    try:
        from PyQt5.QtCore import Qt, QTimer, QPoint, QRect, QSize, pyqtSignal, QUrl
        from PyQt5.QtWidgets import (
            QApplication, QMainWindow, QWidget, QLabel, QMenu, QSystemTrayIcon, QMessageBox
        )
        from PyQt5.QtGui import (
            QPixmap, QCursor, QIcon, QAction, QPainter, QColor, QFont, QPen, QBrush
        )
        from PyQt5.QtMultimedia import QSoundEffect
        PYQT_VERSION = 5
    except ImportError:
        print("[Error] PyQt6 or PyQt5 is required to run Mizu Desktop Pet.")
        print("Please install via: pip install PyQt6")
        sys.exit(1)

# Application directory base path
BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
SPRITES_DIR = ASSETS_DIR / "sprites"
SPRITES_LEFT_DIR = ASSETS_DIR / "sprites_left"
UI_DIR = ASSETS_DIR / "ui"
NOTES_DIR = ASSETS_DIR / "notes"
MEMES_DIR = ASSETS_DIR / "memes"
SOUNDS_DIR = ASSETS_DIR / "sounds"
CONFIG_FILE = BASE_DIR / "config.json"

# Fixed window dimensions for Mizu & Cushion
PET_WIDTH = 220
PET_HEIGHT = 170
CUSHION_WIDTH = 240
CUSHION_HEIGHT = 170

# Sleep duration: 5 minutes (300 seconds)
SLEEP_DURATION_SECONDS = 300

# 10 minutes note cooldown in seconds (600 seconds)
NOTE_COOLDOWN_SECONDS = 600

DEFAULT_CONFIG = {
    "sound_enabled": False,
    "sound_volume": 0.0,
    "stay_on_top": True,
    "speed": 3.2,
    "sleep_duration_seconds": 300,
    "roam_mode": "FULL",     # "FULL", "BOTTOM_HALF", "NEAR_CUSHION"
    "show_boundary": False,
    "cushion_pos": None       # [x, y]
}

def load_config():
    cfg = DEFAULT_CONFIG.copy()
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                cfg.update(saved)
        except Exception as e:
            print(f"[Config] Error reading config: {e}")
    return cfg

def save_config(cfg):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"[Config] Error saving config: {e}")

CONFIG = load_config()


# =============================================================================
# Sound Manager
# =============================================================================
class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.enabled = CONFIG.get("sound_enabled", False)
        self.volume = CONFIG.get("sound_volume", 0.0)
        self._load_sounds()

    def _load_sounds(self):
        sound_names = ["meow", "purr", "patter", "pounce", "paper"]
        for s in sound_names:
            wav_path = SOUNDS_DIR / f"{s}.wav"
            if wav_path.exists():
                try:
                    effect = QSoundEffect()
                    effect.setSource(QUrl.fromLocalFile(str(wav_path)))
                    effect.setVolume(self.volume)
                    self.sounds[s] = effect
                except Exception as e:
                    print(f"[Sound] Failed to load {s}: {e}")

    def play(self, name):
        if not self.enabled:
            return
        effect = self.sounds.get(name)
        if effect:
            effect.play()

    def set_enabled(self, val):
        self.enabled = val
        CONFIG["sound_enabled"] = val
        save_config(CONFIG)

    def set_volume(self, val):
        self.volume = max(0.0, min(1.0, val))
        CONFIG["sound_volume"] = self.volume
        for effect in self.sounds.values():
            effect.setVolume(self.volume)
        save_config(CONFIG)


# =============================================================================
# Boundary Overlay Window (Visual Roam Area Indicator)
# =============================================================================
class BoundaryOverlayWindow(QWidget):
    def __init__(self, pet):
        super().__init__()
        self.pet = pet
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.SubWindow
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        
        self.screen_geo = QApplication.primaryScreen().geometry()
        self.setGeometry(self.screen_geo)
        
        self.active_rect = QRect()
        self.mode_name = "全螢幕漫遊"
        self.visible_timer = QTimer(self)
        self.visible_timer.setSingleShot(True)
        self.visible_timer.timeout.connect(self._on_timer_timeout)
        self.is_permanent = CONFIG.get("show_boundary", False)
        
        if self.is_permanent:
            self.show()
        else:
            self.hide()

    def update_boundary(self, rect, mode_name, flash=False):
        self.active_rect = rect
        self.mode_name = mode_name
        self.screen_geo = QApplication.primaryScreen().geometry()
        self.setGeometry(self.screen_geo)
        self.update()
        
        if flash:
            self.show()
            self.visible_timer.start(4000) # Flash for 4 seconds
        elif self.is_permanent:
            self.show()

    def toggle_permanent(self):
        self.is_permanent = not self.is_permanent
        CONFIG["show_boundary"] = self.is_permanent
        save_config(CONFIG)
        if self.is_permanent:
            self.show()
            self.update()
        else:
            self.hide()
        return self.is_permanent

    def _on_timer_timeout(self):
        if not self.is_permanent:
            self.hide()

    def paintEvent(self, event):
        if self.active_rect.isEmpty():
            return
            
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        
        # Soft pastel dashed border
        pen = QPen(QColor(255, 105, 135, 210), 2.5, Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor(255, 182, 193, 22)))
        painter.drawRoundedRect(self.active_rect, 16, 16)
        
        # Draw cute title pill at top-left of the rectangle
        pill_rect = QRect(self.active_rect.left() + 14, max(10, self.active_rect.top() - 28), 240, 26)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(255, 105, 135, 230)))
        painter.drawRoundedRect(pill_rect, 13, 13)
        
        # Pill text
        painter.setPen(QColor(255, 255, 255))
        font = QFont("Microsoft JhengHei", 9, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(pill_rect, Qt.AlignmentFlag.AlignCenter, f"🐾 米孜活動範圍：{self.mode_name}")


# =============================================================================
# Cushion Window (米孜休息坐墊) - Bottom-Right / Draggable / Right-Click Menu
# =============================================================================
class CushionWindow(QWidget):
    def __init__(self, pet):
        super().__init__()
        self.pet = pet
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.SubWindow
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(CUSHION_WIDTH, CUSHION_HEIGHT)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setToolTip("米孜的專屬休息坐墊\\n- 左鍵可自由拖曳調整位置\\n- 右鍵可查看與設定米孜移動範圍\\n- 雙擊坐墊呼喚米孜過來睡覺")

        # Load cushion image (Pixel art style)
        cushion_path = UI_DIR / "cushion.png"
        if cushion_path.exists():
            self.pixmap = QPixmap(str(cushion_path)).scaled(
                CUSHION_WIDTH, CUSHION_HEIGHT,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation
            )
        else:
            self.pixmap = QPixmap(CUSHION_WIDTH, CUSHION_HEIGHT)
            self.pixmap.fill(QColor(240, 225, 210))

        # Position at bottom-right or saved position
        screen_geo = QApplication.primaryScreen().geometry()
        default_x = screen_geo.width() - CUSHION_WIDTH - 50
        default_y = screen_geo.height() - CUSHION_HEIGHT - 50
        saved_pos = CONFIG.get("cushion_pos")
        if saved_pos and len(saved_pos) == 2:
            self.move(int(saved_pos[0]), int(saved_pos[1]))
        else:
            self.move(int(default_x), int(default_y))

        # Dragging variables
        self.is_dragging = False
        self.drag_offset = QPoint()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.pixmap)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_dragging = True
            self.drag_offset = event.globalPosition().toPoint() - self.pos() if hasattr(event, 'globalPosition') else event.globalPos() - self.pos()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(event.globalPosition().toPoint() if hasattr(event, 'globalPosition') else event.globalPos())
            event.accept()

    def mouseMoveEvent(self, event):
        if self.is_dragging and event.buttons() & Qt.MouseButton.LeftButton:
            g_pos = event.globalPosition().toPoint() if hasattr(event, 'globalPosition') else event.globalPos()
            new_pos = g_pos - self.drag_offset
            self.move(new_pos)
            # If Mizu is resting or sleeping, move Mizu along on top of cushion!
            if self.pet.state in ("SLEEP", "IDLE_LOAF") and not self.pet.is_user_dragging:
                self.pet.pos_x = float(self.x() + (CUSHION_WIDTH - PET_WIDTH) // 2)
                self.pet.pos_y = float(self.y() - 60)
                self.pet.move(int(self.pet.pos_x), int(self.pet.pos_y))
            # If in near cushion mode, update boundary in real time
            if self.pet.roam_mode == "NEAR_CUSHION":
                self.pet.update_boundary_display(flash=False)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.is_dragging:
            self.is_dragging = False
            CONFIG["cushion_pos"] = [self.x(), self.y()]
            save_config(CONFIG)
            if self.pet.roam_mode == "NEAR_CUSHION":
                self.pet.update_boundary_display(flash=True)
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.pet.call_to_cushion_and_sleep()
            event.accept()

    def _show_context_menu(self, global_pos):
        # Flash the current boundary box immediately on right click!
        self.pet.update_boundary_display(flash=True)
        
        menu = QMenu(self)
        
        title_act = QAction("🛋️ 米孜的專屬休息坐墊 (Cozy Cushion)", self)
        title_act.setEnabled(False)
        menu.addAction(title_act)
        menu.addSeparator()

        mode_name_map = {
            "FULL": "全螢幕漫遊 (預設)",
            "BOTTOM_HALF": "僅螢幕下半部活動 (工作不打擾)",
            "NEAR_CUSHION": "圍繞坐墊附近活動 (半徑 450px)"
        }
        cur_name = mode_name_map.get(self.pet.roam_mode, "全螢幕漫遊")
        status_act = QAction(f"📍 目前活動範圍：{cur_name}", self)
        status_act.setEnabled(False)
        menu.addAction(status_act)
        
        is_shown = self.pet.boundary_overlay.is_permanent
        toggle_box_text = "✅ 移動範圍指示框：常駐開啟 (點擊隱藏)" if is_shown else "⬜ 移動範圍指示框：自動隱藏 (點擊常駐顯示)"
        toggle_box_act = menu.addAction(toggle_box_text)
        toggle_box_act.triggered.connect(self._toggle_boundary_box)
        
        menu.addSeparator()

        full_act = menu.addAction("🌐 設定為：全螢幕漫遊 (可在整個桌面探索)")
        full_act.setCheckable(True)
        full_act.setChecked(self.pet.roam_mode == "FULL")
        full_act.triggered.connect(lambda: self._set_mode("FULL"))

        bottom_act = menu.addAction("📌 設定為：僅螢幕下半部活動 (工作看文件不遮擋)")
        bottom_act.setCheckable(True)
        bottom_act.setChecked(self.pet.roam_mode == "BOTTOM_HALF")
        bottom_act.triggered.connect(lambda: self._set_mode("BOTTOM_HALF"))

        cushion_act = menu.addAction("🛋️ 設定為：圍繞坐墊附近活動 (守在坐墊周圍 450px)")
        cushion_act.setCheckable(True)
        cushion_act.setChecked(self.pet.roam_mode == "NEAR_CUSHION")
        cushion_act.triggered.connect(lambda: self._set_mode("NEAR_CUSHION"))

        menu.addSeparator()

        sleep_act = menu.addAction("😴 叫米孜回坐墊睡覺 (5分鐘暖心安睡)")
        sleep_act.triggered.connect(self.pet.call_to_cushion_and_sleep)

        reset_pos_act = menu.addAction("🏠 將坐墊位置重置回螢幕右下角")
        reset_pos_act.triggered.connect(self._reset_position)

        menu.exec(global_pos)

    def _set_mode(self, mode):
        self.pet.set_roam_mode(mode)

    def _toggle_boundary_box(self):
        self.pet.boundary_overlay.toggle_permanent()

    def _reset_position(self):
        screen_geo = QApplication.primaryScreen().geometry()
        x = screen_geo.width() - CUSHION_WIDTH - 50
        y = screen_geo.height() - CUSHION_HEIGHT - 50
        self.move(int(x), int(y))
        CONFIG["cushion_pos"] = [x, y]
        save_config(CONFIG)
        self.pet.update_boundary_display(flash=True)


# =============================================================================
# Draggable Sticky Note / Meme Window (Easily Closeable!)
# =============================================================================
class StickyNoteWindow(QWidget):
    closed = pyqtSignal(object)

    def __init__(self, img_path, start_x, start_y, is_dragged_by_pet=False, target_x=0, target_y=0):
        super().__init__()
        self.img_path = Path(img_path)
        self.is_dragged_by_pet = is_dragged_by_pet
        self.target_x = target_x
        self.target_y = target_y
        self.is_user_dragging = False
        self.user_drag_offset = QPoint()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.SubWindow
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        raw_pix = QPixmap(str(self.img_path))
        self.pixmap = raw_pix.scaled(
            290, 225,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.setFixedSize(self.pixmap.width(), self.pixmap.height())

        self.close_btn_rect = QRect(self.width() - 34, 8, 26, 26)
        self.is_hover_close = False
        self.setMouseTracking(True)
        self.setToolTip("雙擊紙條、點擊右上角紅叉 ✖ 或按右鍵均可關閉收起")

        self.move(int(start_x), int(start_y))
        self.show()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.pixmap)

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        bg_col = QColor(220, 20, 60, 230) if self.is_hover_close else QColor(255, 70, 85, 200)
        painter.setBrush(bg_col)
        painter.setPen(QPen(QColor(255, 255, 255), 2))
        painter.drawEllipse(self.close_btn_rect)

        painter.setPen(QColor(255, 255, 255))
        font = QFont("Arial", 11, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(self.close_btn_rect, Qt.AlignmentFlag.AlignCenter, "✕")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint() if hasattr(event, 'position') else event.pos()
            if self.close_btn_rect.contains(pos):
                self.close()
                return
            self.is_user_dragging = True
            g_pos = event.globalPosition().toPoint() if hasattr(event, 'globalPosition') else event.globalPos()
            self.user_drag_offset = g_pos - self.pos()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self.close()
            event.accept()

    def mouseMoveEvent(self, event):
        pos = event.position().toPoint() if hasattr(event, 'position') else event.pos()
        hover = self.close_btn_rect.contains(pos)
        if hover != self.is_hover_close:
            self.is_hover_close = hover
            self.update()

        if self.is_user_dragging and event.buttons() & Qt.MouseButton.LeftButton:
            g_pos = event.globalPosition().toPoint() if hasattr(event, 'globalPosition') else event.globalPos()
            self.move(g_pos - self.user_drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.is_user_dragging = False

    def mouseDoubleClickEvent(self, event):
        self.close()

    def closeEvent(self, event):
        self.closed.emit(self)
        super().closeEvent(event)

    def update_drag_pos(self, x, y):
        if not self.is_user_dragging:
            self.move(int(x), int(y))


# =============================================================================
# Interactive Toy Window
# =============================================================================
class ToyItem(QWidget):
    def __init__(self, toy_type, x, y):
        super().__init__()
        self.toy_type = toy_type
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.SubWindow
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        file_name = "fish_treat.png" if toy_type == "fish" else "yarn_ball.png"
        p_path = UI_DIR / file_name
        self.pixmap = QPixmap(str(p_path)).scaled(
            44, 44,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.setFixedSize(self.pixmap.size())
        self.move(int(x), int(y))
        self.show()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.pixmap)

    def mousePressEvent(self, event):
        self.close()


# =============================================================================
# Laser Dot Window
# =============================================================================
class LaserDot(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.SubWindow
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        p_path = UI_DIR / "laser_dot.png"
        self.pixmap = QPixmap(str(p_path))
        self.setFixedSize(self.pixmap.size())
        self.hide()

    def follow_cursor(self):
        cursor_pos = QCursor.pos()
        self.move(cursor_pos.x() - self.width() // 2, cursor_pos.y() - self.height() // 2)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.pixmap)


# =============================================================================
# Main Pet Window (Mizu 米孜) - Fixed Size & Local Beside Hearts
# =============================================================================
class MizuPet(QMainWindow):
    def __init__(self):
        super().__init__()

        # Fixed Window settings
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.SubWindow
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setFixedSize(PET_WIDTH, PET_HEIGHT)

        # Sound system
        self.sound = SoundManager()

        # Sprite Manager
        self.sprites = {}
        self.sprites_left = {}
        self._load_sprites()

        # Local Hearts & Zzz
        self.local_hearts = []
        heart_path = UI_DIR / "heart.png"
        self.heart_pixmap = QPixmap(str(heart_path)).scaled(
            26, 26,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        zzz_path = UI_DIR / "zzz.png"
        self.zzz_pixmap = QPixmap(str(zzz_path)).scaled(
            24, 24,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

        # Roaming boundary settings
        self.roam_mode = CONFIG.get("roam_mode", "FULL")

        # Note timer (cooldown: 10 minutes)
        self.last_note_time = time.time()

        # Hover close button at top-right
        self.is_mouse_over = False
        self.hover_close_rect = QRect(PET_WIDTH - 28, 4, 24, 24)

        # State and AI
        self.state = "IDLE_STAND"
        self.facing = "RIGHT"
        self.walk_dir = "SIDE"
        self.frame_index = 0
        self.state_time = 0
        self.max_state_time = 60

        # Create Boundary Overlay & Cushion Window!
        self.boundary_overlay = BoundaryOverlayWindow(self)
        self.cushion = CushionWindow(self)
        self.cushion.show()
        self.cushion.stackUnder(self)

        # Position and physics - Mizu spawns right on top of cushion!
        self.screen_geo = QApplication.primaryScreen().geometry()
        self.pos_x = float(self.cushion.x() + (CUSHION_WIDTH - PET_WIDTH) // 2)
        self.pos_y = float(self.cushion.y() - 60)
        self.target_x = self.pos_x
        self.target_y = self.pos_y
        self.base_speed = CONFIG.get("speed", 3.2)
        self.move(int(self.pos_x), int(self.pos_y))

        # Interactive lists
        self.active_notes = []
        self.active_toys = []
        self.laser_dot = LaserDot()
        self.laser_mode = False
        self.is_dragging_note = False
        self.dragged_note_obj = None

        # User mouse drag
        self.is_user_dragging = False
        self.user_drag_offset = QPoint()

        # Timers
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._game_loop)
        self.anim_timer.start(50)  # 20 FPS

        self.laser_timer = QTimer(self)
        self.laser_timer.timeout.connect(self._update_laser)

        self._setup_tray()

        # Initial position
        self.move(int(self.pos_x), int(self.pos_y))
        self.show()

        # Update initial boundary display
        self.update_boundary_display(flash=False)

        # Initial friendly greeting
        QTimer.singleShot(800, lambda: self.sound.play("meow"))
        QTimer.singleShot(1200, lambda: self._add_local_heart())

    def _load_sprites(self):
        sprite_names = [
            "idle_stand_1", "idle_stand_2", "idle_sit", "idle_loaf", "stalk",
            "walk_1", "walk_2", "walk_3", "walk_4", "walk_5", "walk_6",
            "stretch", "sneak", "sleep", "pounce",
            "sit_front", "sit_look", "stand_side", "sit_back_34", "butt_view",
            "groom_1", "groom_2"
        ]

        for name in sprite_names:
            right_file = SPRITES_DIR / f"{name}.png"
            left_file = SPRITES_LEFT_DIR / f"{name}.png"

            if right_file.exists():
                self.sprites[name] = QPixmap(str(right_file))
            if left_file.exists():
                self.sprites_left[name] = QPixmap(str(left_file))

    def _get_current_pixmap(self):
        table = self.sprites if self.facing == "RIGHT" else self.sprites_left

        if self.state in ("IDLE_STAND", "DRAG_MEME"):
            key = "idle_stand_1" if (self.frame_index // 5) % 2 == 0 else "idle_stand_2"
        elif self.state == "IDLE_SIT":
            key = "sit_look" if (self.frame_index // 6) % 2 == 0 else "idle_sit"
        elif self.state == "IDLE_LOAF":
            key = "idle_loaf"
        elif self.state in ("WALK", "WALK_TO_CUSHION", "CHASE_MOUSE", "CHASE_LASER"):
            if self.walk_dir == "UP":
                waddle = (self.frame_index // 4) % 2 == 0
                table = self.sprites if waddle else self.sprites_left
                key = "butt_view"
            elif self.walk_dir == "DOWN":
                step = (self.frame_index // 4) % 2 == 0
                key = "sit_front" if step else "sit_look"
                waddle = ((self.frame_index // 4) % 4) < 2
                table = self.sprites if waddle else self.sprites_left
            else:
                table = self.sprites if self.facing == "RIGHT" else self.sprites_left
                walk_frame = (self.frame_index % 6) + 1
                key = f"walk_{walk_frame}"
        elif self.state == "STALK":
            key = "stalk"
        elif self.state == "SNEAK":
            key = "sneak"
        elif self.state == "POUNCE":
            key = "pounce"
        elif self.state == "STRETCH":
            key = "stretch"
        elif self.state == "GROOM":
            key = "groom_1" if (self.frame_index // 4) % 2 == 0 else "groom_2"
        elif self.state == "SLEEP":
            key = "sleep"
        elif self.state == "BUTT_VIEW":
            key = "butt_view"
        elif self.state == "SIT_FRONT":
            key = "sit_front"
        else:
            key = "idle_stand_1"

        return table.get(key, list(table.values())[0] if table else QPixmap())

    # -------------------------------------------------------------------------
    # Roam Area Bounds Calculation
    # -------------------------------------------------------------------------
    def get_roam_rect(self):
        screen = QApplication.primaryScreen()
        geo = screen.geometry() if screen else self.screen_geo
        margin = 60

        if self.roam_mode == "BOTTOM_HALF":
            top = int(geo.height() * 0.52)
            bottom = geo.height() - PET_HEIGHT - 35
            left = margin
            right = geo.width() - PET_WIDTH - margin
            return QRect(left, top, max(100, right - left + PET_WIDTH), max(80, bottom - top + PET_HEIGHT))
            
        elif self.roam_mode == "NEAR_CUSHION":
            cx = self.cushion.x() + CUSHION_WIDTH // 2
            cy = self.cushion.y() + CUSHION_HEIGHT // 2
            radius = 450
            left = max(margin, cx - radius)
            right = min(geo.width() - PET_WIDTH - margin, cx + radius - PET_WIDTH)
            top = max(margin, cy - radius)
            bottom = min(geo.height() - PET_HEIGHT - 35, cy + radius - PET_HEIGHT)
            return QRect(left, top, max(100, right - left + PET_WIDTH), max(80, bottom - top + PET_HEIGHT))
            
        else:  # "FULL"
            left = margin
            top = margin
            right = geo.width() - PET_WIDTH - margin
            bottom = geo.height() - PET_HEIGHT - 35
            return QRect(left, top, max(100, right - left + PET_WIDTH), max(80, bottom - top + PET_HEIGHT))

    def set_roam_mode(self, mode):
        self.roam_mode = mode
        CONFIG["roam_mode"] = mode
        save_config(CONFIG)
        self.update_boundary_display(flash=True)
        # If currently roaming outside new bounds, walk into bounds
        rect = self.get_roam_rect()
        if not rect.contains(int(self.pos_x), int(self.pos_y)):
            self.target_x = max(rect.left(), min(rect.right() - PET_WIDTH, self.pos_x))
            self.target_y = max(rect.top(), min(rect.bottom() - PET_HEIGHT, self.pos_y))
            self.state = "WALK"
            self.max_state_time = 120

    def update_boundary_display(self, flash=False):
        mode_name_map = {
            "FULL": "全螢幕漫遊 (整個桌面)",
            "BOTTOM_HALF": "僅螢幕下半部活動 (不遮擋工作)",
            "NEAR_CUSHION": "圍繞坐墊附近活動 (半徑 450px)"
        }
        rect = self.get_roam_rect()
        mode_name = mode_name_map.get(self.roam_mode, "全螢幕漫遊")
        self.boundary_overlay.update_boundary(rect, mode_name, flash=flash)

    # -------------------------------------------------------------------------
    # Game Loop & State Machine
    # -------------------------------------------------------------------------
    def _game_loop(self):
        self.frame_index += 1
        self.state_time += 1

        screen = QApplication.primaryScreen()
        if screen:
            self.screen_geo = screen.geometry()

        # Update local hearts / Zzz
        for h in list(self.local_hearts):
            h["y"] -= 0.8
            h["life"] += 1
            if h["life"] >= h["max_life"]:
                self.local_hearts.remove(h)

        # Execute current state logic
        if self.state == "WALK":
            self._handle_walk()
        elif self.state == "WALK_TO_CUSHION":
            self._handle_walk_to_cushion()
        elif self.state == "DRAG_MEME":
            self._handle_drag_meme()
        elif self.state == "CHASE_LASER":
            self._handle_chase_laser()
        elif self.state == "CHASE_MOUSE":
            self._handle_chase_mouse()
        elif self.state == "STALK":
            self._handle_stalk()
        elif self.state == "SLEEP":
            self._handle_sleep()
        elif self.state == "GROOM":
            self._handle_groom()
        else:
            if self.state_time >= self.max_state_time:
                self._choose_next_state()

        self.move(int(self.pos_x), int(self.pos_y))
        self.update()

    def call_to_cushion_and_sleep(self):
        # Mizu walks to cushion and sleeps for 5 minutes!
        self.target_x = self.cushion.x() + (CUSHION_WIDTH - PET_WIDTH) // 2
        self.target_y = self.cushion.y() - 60
        self.state = "WALK_TO_CUSHION"
        self.state_time = 0
        self.max_state_time = 400
        self.sound.play("meow")
        self._add_local_heart()

    def _choose_next_state(self):
        self.frame_index = 0
        self.state_time = 0

        if self.laser_mode:
            self.state = "CHASE_LASER"
            return

        if self.active_toys:
            toy = self.active_toys[0]
            self.target_x = toy.x() - PET_WIDTH // 2 + 30
            self.target_y = toy.y() - PET_HEIGHT + 40
            self.state = "WALK"
            self.max_state_time = 200
            return

        now = time.time()
        if (now - self.last_note_time >= NOTE_COOLDOWN_SECONDS) and len(self.active_notes) == 0:
            self.last_note_time = now
            self._start_dragging_meme()
            return

        choices = [
            ("WALK", 48),
            ("IDLE_STAND", 18),
            ("IDLE_SIT", 14),
            ("GROOM", 12),
            ("STRETCH", 8),
            ("IDLE_LOAF", 10),
            ("SLEEP", 10),
            ("BUTT_VIEW", 6),
        ]

        states, weights = zip(*choices)
        chosen = random.choices(states, weights=weights, k=1)[0]

        if chosen == "SLEEP":
            # Walk to cushion and sleep for 5 minutes!
            self.call_to_cushion_and_sleep()
            return

        self.state = chosen

        if chosen == "WALK":
            rect = self.get_roam_rect()
            min_x = rect.left()
            max_x = max(min_x, rect.right() - PET_WIDTH)
            min_y = rect.top()
            max_y = max(min_y, rect.bottom() - PET_HEIGHT)

            r_walk = random.random()
            if r_walk < 0.30:
                # Upwards
                self.target_x = int(max(min_x, min(max_x, self.pos_x + random.randint(-90, 90))))
                self.target_y = int(max(min_y, self.pos_y - random.randint(80, 220)))
            elif r_walk < 0.60:
                # Downwards
                self.target_x = int(max(min_x, min(max_x, self.pos_x + random.randint(-90, 90))))
                self.target_y = int(min(max_y, self.pos_y + random.randint(80, 220)))
            elif r_walk < 0.80:
                # Along bottom
                self.target_x = random.randint(min_x, max_x)
                self.target_y = max_y
            else:
                # Random
                self.target_x = random.randint(min_x, max_x)
                self.target_y = random.randint(min_y, max_y)

            self.max_state_time = random.randint(90, 180)

        elif chosen in ("IDLE_STAND", "IDLE_SIT", "IDLE_LOAF"):
            self.max_state_time = random.randint(40, 90)

        elif chosen == "GROOM":
            self.max_state_time = random.randint(50, 80)

        elif chosen == "STRETCH":
            self.max_state_time = 40

        elif chosen == "BUTT_VIEW":
            self.max_state_time = 35

    # -------------------------------------------------------------------------
    # State Handlers
    # -------------------------------------------------------------------------
    def _handle_walk(self):
        dx = self.target_x - self.pos_x
        dy = self.target_y - self.pos_y
        dist = math.hypot(dx, dy)

        if dist < 8 or self.state_time >= self.max_state_time:
            self.walk_dir = "SIDE"
            if self.active_toys:
                toy = self.active_toys.pop(0)
                toy.close()
                self.sound.play("purr")
                self.sound.play("meow")
                self._add_local_heart()
                self.state = "GROOM"
                self.state_time = 0
                self.max_state_time = 60
                return
            self._choose_next_state()
            return

        abs_dx = abs(dx)
        abs_dy = abs(dy)
        if abs_dy > 1.2 * abs_dx and abs_dy > 12:
            self.walk_dir = "UP" if dy < 0 else "DOWN"
        else:
            self.walk_dir = "SIDE"
            self.facing = "RIGHT" if dx >= 0 else "LEFT"

        speed = self.base_speed
        self.pos_x += (dx / dist) * speed
        self.pos_y += (dy / dist) * speed

        if self.frame_index % 8 == 0 and random.random() < 0.35:
            self.sound.play("patter")

    def _handle_walk_to_cushion(self):
        # Update target in case cushion moved
        self.target_x = self.cushion.x() + (CUSHION_WIDTH - PET_WIDTH) // 2
        self.target_y = self.cushion.y() - 60
        
        dx = self.target_x - self.pos_x
        dy = self.target_y - self.pos_y
        dist = math.hypot(dx, dy)

        if dist < 10 or self.state_time >= self.max_state_time:
            # Reached cushion! Settle in and sleep 5 minutes!
            self.pos_x = self.target_x
            self.pos_y = self.target_y
            self.state = "SLEEP"
            self.state_time = 0
            self.max_state_time = SLEEP_DURATION_SECONDS * 20  # 5 minutes = 6000 frames at 20fps
            self.sound.play("purr")
            self._add_local_heart()
            return

        abs_dx = abs(dx)
        abs_dy = abs(dy)
        if abs_dy > 1.2 * abs_dx and abs_dy > 12:
            self.walk_dir = "UP" if dy < 0 else "DOWN"
        else:
            self.walk_dir = "SIDE"
            self.facing = "RIGHT" if dx >= 0 else "LEFT"

        speed = self.base_speed * 1.15
        self.pos_x += (dx / dist) * speed
        self.pos_y += (dy / dist) * speed

        if self.frame_index % 8 == 0 and random.random() < 0.35:
            self.sound.play("patter")

    def _handle_sleep(self):
        if self.frame_index % 30 == 0:
            self._add_local_zzz()

        if self.state_time >= self.max_state_time:
            # 5 minutes sleep finished! Naturally wake up!
            self.state = "STRETCH"
            self.state_time = 0
            self.max_state_time = 40
            self.sound.play("meow")
            self._add_local_heart()

    def _handle_groom(self):
        if self.frame_index % 25 == 0 and random.random() < 0.4:
            self.sound.play("purr")
        if self.state_time >= self.max_state_time:
            self._choose_next_state()

    def _handle_chase_mouse(self):
        cursor_pos = QCursor.pos()
        target_x = cursor_pos.x() - PET_WIDTH // 2
        target_y = cursor_pos.y() - PET_HEIGHT // 2

        dx = target_x - self.pos_x
        dy = target_y - self.pos_y
        dist = math.hypot(dx, dy)

        abs_dx = abs(dx)
        abs_dy = abs(dy)
        if abs_dy > 1.2 * abs_dx and abs_dy > 12:
            self.walk_dir = "UP" if dy < 0 else "DOWN"
        else:
            self.walk_dir = "SIDE"
            self.facing = "RIGHT" if dx >= 0 else "LEFT"

        if dist > 35:
            speed = self.base_speed * 1.5
            self.pos_x += (dx / dist) * speed
            self.pos_y += (dy / dist) * speed
        else:
            self.walk_dir = "SIDE"
            self.state = "POUNCE"
            self.sound.play("pounce")
            self._add_local_heart()
            self.state_time = 0
            self.max_state_time = 25

    def _handle_stalk(self):
        cursor_pos = QCursor.pos()
        dx = cursor_pos.x() - (self.pos_x + PET_WIDTH // 2)
        self.facing = "RIGHT" if dx >= 0 else "LEFT"
        if self.state_time >= self.max_state_time:
            self.state = "POUNCE"
            self.sound.play("pounce")
            self._add_local_heart()
            self.state_time = 0
            self.max_state_time = 20

    # -------------------------------------------------------------------------
    # Sweet Note Delivery
    # -------------------------------------------------------------------------
    def _start_dragging_meme(self):
        available_notes = list(NOTES_DIR.glob("*.png")) + list(MEMES_DIR.glob("*.png"))
        if not available_notes:
            self._choose_next_state()
            return

        chosen_img = random.choice(available_notes)

        from_left = self.pos_x < self.screen_geo.width() // 2
        start_x = -150 if from_left else self.screen_geo.width() + 50
        start_y = max(80, min(self.screen_geo.height() - 350, int(self.pos_y)))

        dest_x = random.randint(180, self.screen_geo.width() - 400)
        dest_y = random.randint(100, self.screen_geo.height() - 360)

        self.pos_x = start_x
        self.pos_y = start_y
        self.target_x = dest_x
        self.target_y = dest_y

        self.state = "DRAG_MEME"
        self.is_dragging_note = True
        self.facing = "RIGHT" if dest_x >= start_x else "LEFT"

        note_win = StickyNoteWindow(
            chosen_img,
            start_x=start_x,
            start_y=start_y,
            is_dragged_by_pet=True,
            target_x=dest_x,
            target_y=dest_y
        )
        note_win.closed.connect(self._on_note_closed)
        self.active_notes.append(note_win)
        self.dragged_note_obj = note_win

        self.sound.play("paper")

    def _handle_drag_meme(self):
        if not self.dragged_note_obj:
            self._choose_next_state()
            return

        dx = self.target_x - self.pos_x
        dy = self.target_y - self.pos_y
        dist = math.hypot(dx, dy)

        if dist < 12:
            self.dragged_note_obj.is_dragged_by_pet = False
            self.dragged_note_obj = None
            self.is_dragging_note = False
            self.state = "GROOM"
            self.sound.play("meow")
            self._add_local_heart()
            self.state_time = 0
            self.max_state_time = 50
            return

        speed = self.base_speed * 1.3
        self.pos_x += (dx / dist) * speed
        self.pos_y += (dy / dist) * speed
        self.facing = "RIGHT" if dx >= 0 else "LEFT"

        note_offset_x = 140 if self.facing == "RIGHT" else -self.dragged_note_obj.width() + 40
        note_offset_y = -30
        self.dragged_note_obj.update_drag_pos(self.pos_x + note_offset_x, self.pos_y + note_offset_y)

    def _on_note_closed(self, note_win):
        if note_win in self.active_notes:
            self.active_notes.remove(note_win)

    def clear_all_notes(self):
        for note in list(self.active_notes):
            note.close()
        self.active_notes.clear()

    # -------------------------------------------------------------------------
    # Laser Pointer Mode
    # -------------------------------------------------------------------------
    def toggle_laser(self):
        self.laser_mode = not self.laser_mode
        if self.laser_mode:
            self.laser_dot.show()
            self.laser_timer.start(16)
            self.state = "CHASE_LASER"
            self.sound.play("meow")
        else:
            self.laser_dot.hide()
            self.laser_timer.stop()
            self._choose_next_state()

    def _update_laser(self):
        if self.laser_mode:
            self.laser_dot.follow_cursor()

    def _handle_chase_laser(self):
        cursor_pos = QCursor.pos()
        target_x = cursor_pos.x() - PET_WIDTH // 2
        target_y = cursor_pos.y() - PET_HEIGHT // 2

        dx = target_x - self.pos_x
        dy = target_y - self.pos_y
        dist = math.hypot(dx, dy)

        abs_dx = abs(dx)
        abs_dy = abs(dy)
        if abs_dy > 1.2 * abs_dx and abs_dy > 12:
            self.walk_dir = "UP" if dy < 0 else "DOWN"
        else:
            self.walk_dir = "SIDE"
            self.facing = "RIGHT" if dx >= 0 else "LEFT"

        if dist > 40:
            speed = self.base_speed * 2.2
            self.pos_x += (dx / dist) * speed
            self.pos_y += (dy / dist) * speed
            self.state = "WALK"
        else:
            self.walk_dir = "SIDE"
            self.state = "POUNCE"
            self.sound.play("pounce")
            self._add_local_heart()

    # -------------------------------------------------------------------------
    # Toys & Treats
    # -------------------------------------------------------------------------
    def spawn_toy(self, toy_type="fish"):
        screen_center_x = self.screen_geo.width() // 2 + random.randint(-200, 200)
        screen_center_y = self.screen_geo.height() - 250
        toy = ToyItem(toy_type, screen_center_x, screen_center_y)
        self.active_toys.append(toy)

        self.target_x = screen_center_x - PET_WIDTH // 2 + 30
        self.target_y = screen_center_y - PET_HEIGHT + 40
        self.state = "WALK"
        self.sound.play("meow")

    # -------------------------------------------------------------------------
    # Petting & Affection
    # -------------------------------------------------------------------------
    def pet(self):
        # If sleeping, petting wakes Mizu up happily!
        if self.state == "SLEEP":
            self.state = "STRETCH"
            self.state_time = 0
            self.max_state_time = 35
            self.sound.play("meow")
            self.sound.play("purr")
            self._add_local_heart()
            return
            
        self.state = "GROOM"
        self.state_time = 0
        self.max_state_time = 60
        self.sound.play("purr")
        self.sound.play("meow")
        self._add_local_heart()

    def _add_local_heart(self):
        if len(self.local_hearts) >= 3:
            return
        hx = float(random.randint(95, 125))
        hy = 32.0
        self.local_hearts.append({
            "type": "heart",
            "x": hx,
            "y": hy,
            "life": 0,
            "max_life": 22
        })

    def _add_local_zzz(self):
        if len([h for h in self.local_hearts if h.get("type") == "zzz"]) >= 2:
            return
        self.local_hearts.append({
            "type": "zzz",
            "x": float(random.randint(110, 130)),
            "y": 28.0,
            "life": 0,
            "max_life": 28
        })

    # -------------------------------------------------------------------------
    # Paint Event
    # -------------------------------------------------------------------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        pixmap = self._get_current_pixmap()
        if not pixmap.isNull():
            painter.drawPixmap(0, 0, pixmap)

        for h in self.local_hearts:
            alpha = max(0.0, 1.0 - (h["life"] / h["max_life"]))
            painter.setOpacity(alpha)
            p = self.heart_pixmap if h["type"] == "heart" else self.zzz_pixmap
            painter.drawPixmap(int(h["x"]), int(h["y"]), p)

        painter.setOpacity(1.0)

        # Hover close button [X]
        if self.is_mouse_over:
            painter.setBrush(QColor(255, 70, 85, 220))
            painter.setPen(QPen(QColor(255, 255, 255), 1.5))
            painter.drawEllipse(self.hover_close_rect)

            painter.setPen(QColor(255, 255, 255))
            font = QFont("Arial", 10, QFont.Weight.Bold)
            painter.setFont(font)
            painter.drawText(self.hover_close_rect, Qt.AlignmentFlag.AlignCenter, "✕")

    # -------------------------------------------------------------------------
    # Mouse & Keyboard Events
    # -------------------------------------------------------------------------
    def enterEvent(self, event):
        self.is_mouse_over = True
        self.update()

    def leaveEvent(self, event):
        self.is_mouse_over = False
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint() if hasattr(event, 'position') else event.pos()
            if self.is_mouse_over and self.hover_close_rect.contains(pos):
                self.quit_app()
                return

            self.is_user_dragging = True
            g_pos = event.globalPosition().toPoint() if hasattr(event, 'globalPosition') else event.globalPos()
            self.user_drag_offset = g_pos - self.pos()
            self.pet()
            event.accept()

        elif event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(event.globalPosition().toPoint() if hasattr(event, 'globalPosition') else event.globalPos())
            event.accept()

    def mouseMoveEvent(self, event):
        if self.is_user_dragging and event.buttons() & Qt.MouseButton.LeftButton:
            g_pos = event.globalPosition().toPoint() if hasattr(event, 'globalPosition') else event.globalPos()
            new_pos = g_pos - self.user_drag_offset
            self.pos_x = float(new_pos.x())
            self.pos_y = float(new_pos.y())
            self.move(new_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_user_dragging = False

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.quit_app()
        elif event.key() == Qt.Key.Key_Q and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.quit_app()

    # -------------------------------------------------------------------------
    # Context Menu & System Tray
    # -------------------------------------------------------------------------
    def _create_menu(self):
        menu = QMenu(self)

        title_act = QAction("🐾 鏟屎官的專屬米孜 (Mizu Desktop Pet)", self)
        title_act.setEnabled(False)
        menu.addAction(title_act)
        menu.addSeparator()

        pet_act = menu.addAction("💕 摸摸米孜 (米孜蹭蹭鏟屎官的手)")
        pet_act.triggered.connect(self.pet)

        feed_act = menu.addAction("🐟 餵食小魚乾 (米孜開心地吃點心)")
        feed_act.triggered.connect(lambda: self.spawn_toy("fish"))

        yarn_act = menu.addAction("🧶 丟毛線球玩具 (米孜最愛的玩具)")
        yarn_act.triggered.connect(lambda: self.spawn_toy("yarn"))

        laser_text = "🔴 關閉雷射筆" if self.laser_mode else "🔴 雷射筆追逐 (紅點跟隨滑鼠)"
        laser_act = menu.addAction(laser_text)
        laser_act.triggered.connect(self.toggle_laser)

        note_act = menu.addAction("💌 送愛心小紙條給鏟屎官")
        note_act.triggered.connect(self._start_dragging_meme)

        menu.addSeparator()

        sleep_cushion_act = menu.addAction("🛋️ 回坐墊睡覺 (5分鐘暖心安睡)")
        sleep_cushion_act.triggered.connect(self.call_to_cushion_and_sleep)

        wake_act = menu.addAction("☀️ 輕輕喚醒米孜 (Wake up)")
        wake_act.triggered.connect(lambda: self._choose_next_state())

        stretch_act = menu.addAction("🙆 伸大懶腰，為鏟屎官打氣！(Big Stretch)")
        stretch_act.triggered.connect(lambda: self._set_state("STRETCH", 40))

        butt_act = menu.addAction("🍑 秀出可愛屁屁療癒鏟屎官 (Show Butt)")
        butt_act.triggered.connect(lambda: self._set_state("BUTT_VIEW", 40))

        menu.addSeparator()

        clear_notes_act = menu.addAction("🧹 收起桌面上所有的便條紙")
        clear_notes_act.triggered.connect(self.clear_all_notes)

        # Roam area settings submenu
        range_menu = menu.addMenu("📐 移動範圍設定 (Roam Bounds)")
        full_act = range_menu.addAction("🌐 全螢幕漫遊 (預設)")
        full_act.setCheckable(True)
        full_act.setChecked(self.roam_mode == "FULL")
        full_act.triggered.connect(lambda: self.set_roam_mode("FULL"))
        
        bottom_act = range_menu.addAction("📌 僅螢幕下半部活動 (工作不打擾)")
        bottom_act.setCheckable(True)
        bottom_act.setChecked(self.roam_mode == "BOTTOM_HALF")
        bottom_act.triggered.connect(lambda: self.set_roam_mode("BOTTOM_HALF"))
        
        near_act = range_menu.addAction("🛋️ 圍繞坐墊附近活動 (半徑 450px)")
        near_act.setCheckable(True)
        near_act.setChecked(self.roam_mode == "NEAR_CUSHION")
        near_act.triggered.connect(lambda: self.set_roam_mode("NEAR_CUSHION"))
        
        range_menu.addSeparator()
        box_act = range_menu.addAction("👁️ 切換常駐顯示移動範圍框")
        box_act.setCheckable(True)
        box_act.setChecked(self.boundary_overlay.is_permanent)
        box_act.triggered.connect(lambda: self.boundary_overlay.toggle_permanent())

        sound_text = "🔊 音效：已開啟 (點擊關閉)" if self.sound.enabled else "🔇 音效：已關閉 (點擊開啟聲音)"
        sound_act = menu.addAction(sound_text)
        sound_act.triggered.connect(lambda: self.sound.set_enabled(not self.sound.enabled))

        menu.addSeparator()

        exit_act = menu.addAction("❌ 完全退出程式 (Exit Mizu)")
        exit_act.triggered.connect(self.quit_app)

        return menu

    def _show_context_menu(self, global_pos):
        menu = self._create_menu()
        menu.exec(global_pos)

    def _set_state(self, s, dur):
        self.state = s
        self.state_time = 0
        self.max_state_time = dur
        if s == "SLEEP":
            self.sound.play("purr")
        elif s == "STRETCH":
            self.sound.play("meow")

    def _setup_tray(self):
        icon_path = UI_DIR / "tray_icon.png"
        if not icon_path.exists():
            icon_path = UI_DIR / "heart.png"
        self.tray_icon = QSystemTrayIcon(QIcon(str(icon_path)), self)
        self.tray_icon.setToolTip("米孜桌寵 (Mizu Desktop Pet)")
        self.tray_icon.setContextMenu(self._create_menu())
        self.tray_icon.show()

    def quit_app(self):
        self.anim_timer.stop()
        self.laser_timer.stop()
        self.clear_all_notes()
        for toy in self.active_toys:
            toy.close()
        self.laser_dot.close()
        self.cushion.close()
        self.boundary_overlay.close()
        self.tray_icon.hide()
        self.close()
        QApplication.quit()


# =============================================================================
# Main Entry Point
# =============================================================================
def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    app_icon_path = UI_DIR / "tray_icon.png"
    if app_icon_path.exists():
        app.setWindowIcon(QIcon(str(app_icon_path)))

    pet = MizuPet()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
