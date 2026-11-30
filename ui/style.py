BG       = "#09090b"
SURFACE  = "#111114"
SURFACE2 = "#18181c"
BORDER   = "#232329"
ACCENT   = "#ff6a00"


def app_style(font: str = "Poppins") -> str:
    return f"""
* {{ font-family: '{font}', 'Segoe UI'; color: #e4e4e7; }}
QMainWindow, #Central {{ background: {BG}; }}
QToolTip {{ background: #1c1c21; color: #f4f4f5; border: 1px solid #2c2c33; padding: 6px 8px; border-radius: 6px; }}

/* ── scroll ── */
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 4px 0; }}
QScrollBar::handle:vertical {{ background: #2a2a31; border-radius: 4px; min-height: 40px; }}
QScrollBar::handle:vertical:hover {{ background: #3a3a42; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
QScrollBar:horizontal {{ height: 0; }}

/* ── icon rail ── */
#Rail {{ background: {BG}; border-right: 1px solid #141418; }}
#RailBtn {{ background: transparent; border: none; border-radius: 12px; }}
#RailBtn:hover {{ background: #18181c; }}
#RailBtn:checked {{ background: {ACCENT}; }}
#RailVersion {{ color: #4a4a52; font-size: 9px; font-weight: 600; }}

/* ── top bar ── */
#TopBar {{ background: {BG}; }}
#Search {{ background: #141417; border: 1px solid #1f1f25; border-radius: 10px; padding: 8px 10px; font-size: 12px; color: #f4f4f5; }}
#Search:focus {{ border-color: rgba(255,106,0,140); }}
#TopIconBtn {{ background: transparent; border: none; border-radius: 8px; }}
#TopIconBtn:hover {{ background: #18181c; }}
#LiveChip {{ background: #18181c; border-radius: 12px; padding: 4px 12px; font-size: 11px; font-weight: 700; color: #8b8b94; }}
#LiveChip[on="true"] {{ background: rgba(255,106,0,38); color: #ff8a3d; }}

/* ── pages ── */
#Page {{ background: {BG}; }}
#BannerTitle {{ color: #ffffff; font-size: 30px; font-weight: 800; background: transparent; }}
#BannerSub {{ color: rgba(255,255,255,190); font-size: 13px; font-weight: 500; background: transparent; }}
#BannerKicker {{ color: #ff8a3d; font-size: 11px; font-weight: 800; letter-spacing: 2px; background: transparent; }}
#SectionTitle {{ color: #ffffff; font-size: 20px; font-weight: 800; }}
#Muted {{ color: #8b8b94; font-size: 11px; }}
#Hint {{ color: #6b6b74; font-size: 11px; }}

#Chip {{ background: #18181c; border: none; border-radius: 8px; padding: 7px 16px; font-size: 11px; font-weight: 700; color: #c9c9d1; }}
#Chip:hover {{ background: #222228; color: #ffffff; }}
#Chip:checked {{ background: {ACCENT}; color: #ffffff; }}

#PrimaryBtn {{ background: {ACCENT}; border: none; border-radius: 9px; padding: 9px 18px; font-size: 12px; font-weight: 700; color: #ffffff; }}
#PrimaryBtn:hover {{ background: #ff7f22; }}
#PrimaryBtn:pressed {{ background: #e65f00; }}
#DarkBtn {{ background: rgba(20,20,24,220); border: 1px solid rgba(255,255,255,30); border-radius: 9px; padding: 9px 16px; font-size: 12px; font-weight: 700; color: #ffffff; }}
#DarkBtn:hover {{ background: rgba(40,40,46,230); }}
#GhostBtn {{ background: #18181c; border: 1px solid #26262c; border-radius: 9px; padding: 8px 16px; font-size: 12px; font-weight: 600; color: #d4d4d8; }}
#GhostBtn:hover {{ background: #202026; color: #ffffff; border-color: #34343c; }}

/* ── right panel ── */
#SidePanel {{ background: {SURFACE}; border-radius: 16px; }}
#PanelName {{ color: #ffffff; font-size: 16px; font-weight: 800; }}
#PanelBy {{ color: #8b8b94; font-size: 11px; font-style: italic; }}
#PanelDesc {{ color: #a1a1aa; font-size: 11px; }}
#Caption {{ color: #6b6b74; font-size: 10px; font-weight: 800; letter-spacing: 1.5px; }}

/* ── control pill ── */
#Pill {{ background: rgba(28,28,33,240); border: 1px solid #2c2c33; border-radius: 22px; }}
#PillBtn {{ background: #26262c; border: none; border-radius: 22px; }}
#PillBtn:hover {{ background: #303037; }}
#PillBtn:checked {{ background: rgba(255,106,0,50); }}
#PillBtn[danger="true"]:checked {{ background: rgba(239,68,68,70); }}
#PowerBtn {{ background: #26262c; border: none; border-radius: 22px; }}
#PowerBtn:hover {{ background: #303037; }}
#PowerBtn[on="true"] {{ background: rgba(255,106,0,55); }}
#MicBtn {{ border: 3px solid #3a3a42; border-radius: 42px; background: qradialgradient(cx:0.5, cy:0.4, radius:0.7, fx:0.5, fy:0.3, stop:0 #3a3a42, stop:1 #1c1c21); }}
#MicBtn[on="true"] {{ border: 3px solid #ffb27a; background: qradialgradient(cx:0.5, cy:0.4, radius:0.7, fx:0.5, fy:0.3, stop:0 #ff9a4d, stop:1 #ff5e00); }}

/* ── footer ── */
#Footer {{ background: transparent; }}
#Footer QComboBox {{ background: rgba(255,255,255,8); border: 1px solid rgba(255,255,255,22); }}
#Footer QComboBox:hover {{ border-color: rgba(255,106,0,120); }}
#FooterCaption {{ color: #6b6b74; font-size: 9px; font-weight: 800; letter-spacing: 1.5px; }}
#StatusTitle {{ color: #a1a1aa; font-size: 13px; font-weight: 800; }}
#StatusTitle[on="true"] {{ color: #ff8a3d; }}
#StatusSub {{ color: #6b6b74; font-size: 10px; }}
#FooterIconBtn {{ background: rgba(255,255,255,8); border: 1px solid rgba(255,255,255,22); border-radius: 9px; }}
#FooterIconBtn:hover {{ background: #222228; border-color: {ACCENT}; }}

QComboBox {{ background: #18181c; border: 1px solid #26262c; border-radius: 9px; padding: 7px 30px 7px 12px; font-size: 11px; color: #e4e4e7; }}
QComboBox:hover {{ border-color: #3a3a42; }}
QComboBox:focus {{ border-color: rgba(255,106,0,140); }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox QAbstractItemView {{ background: #18181c; border: 1px solid #2c2c33; border-radius: 8px; padding: 4px; selection-background-color: rgba(255,106,0,60); color: #e4e4e7; outline: none; }}

/* ── settings ── */
#TabBtn {{ background: transparent; border: none; border-bottom: 2px solid transparent; padding: 10px 14px; font-size: 13px; font-weight: 600; color: #a1a1aa; }}
#TabBtn:hover {{ color: #ffffff; }}
#TabBtn:checked {{ color: {ACCENT}; border-bottom: 2px solid {ACCENT}; }}
#TabLine {{ background: #1f1f25; }}
#SubTab {{ background: #18181c; border: none; border-radius: 9px; padding: 9px 16px; font-size: 12px; font-weight: 700; color: #d4d4d8; }}
#SubTab:hover {{ background: #202026; }}
#SubTab:checked {{ background: rgba(255,106,0,40); color: #ff8a3d; }}
#Card {{ background: {SURFACE}; border-radius: 14px; }}
#CardTitle {{ color: #ffffff; font-size: 13px; font-weight: 700; }}
#RowLabel {{ color: #e4e4e7; font-size: 12px; font-weight: 500; }}
#RowLine {{ background: #1f1f25; }}
#ShortcutBtn {{ background: #1e1e23; border: 1px solid #2a2a31; border-radius: 7px; padding: 5px 10px; font-size: 10px; font-weight: 700; color: #8b8b94; }}
#ShortcutBtn:hover {{ border-color: {ACCENT}; color: #ffffff; }}
#ShortcutBtn[bound="true"] {{ color: #ffffff; background: #26262c; }}

/* ── dialogs ── */
QDialog#Dialog, QMessageBox, QMenu {{ background: #141417; }}
#DialogTitle {{ color: #ffffff; font-size: 14px; font-weight: 700; }}
#CaptureBox {{ background: #0e0e11; border: 1.5px dashed {ACCENT}; border-radius: 10px; color: #ff8a3d; font-size: 13px; font-weight: 700; }}
QMenu {{ border: 1px solid #2c2c33; border-radius: 8px; padding: 4px; }}
QMenu::item {{ padding: 7px 18px 7px 12px; border-radius: 6px; font-size: 12px; }}
QMenu::item:selected {{ background: rgba(255,106,0,55); }}
QMessageBox QPushButton {{ background: #18181c; border: 1px solid #26262c; border-radius: 8px; padding: 6px 16px; min-width: 60px; }}
QLineEdit {{ background: #141417; border: 1px solid #26262c; border-radius: 8px; padding: 7px 10px; }}
"""


def repolish(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()
