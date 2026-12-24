from . import theme

ACCENT = theme.ACCENT


def app_style(font: str = "Poppins") -> str:
    p = theme.P
    light = theme.is_light()
    # light: lighter navy at the top, ending exactly on the footer colour so the rail and the
    # footer read as one continuous L-shaped frame (no corner where they meet)
    if "rail_top" in p:      # signature: navy rail fading into the navy footer
        rail_bg = (f"qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {p['rail_top']}, "
                   f"stop:0.55 {p['rail_mid']}, stop:1 {p['rail']})")
    elif light:              # light: warm peach glow at the top
        rail_bg = f"qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #fff0e4, stop:0.18 {p['rail']}, stop:1 {p['rail']})"
    else:
        rail_bg = p["rail"]
    card_border = f"border: 1px solid {p['border']};" if light else "border: none;"
    return f"""
* {{ font-family: '{font}', 'Segoe UI'; color: {p['text2']}; }}
QMainWindow, #Central {{ background: {p['bg']}; }}
QToolTip {{ background: {p['tooltip']}; color: {p['text']}; border: 1px solid {p['border2']}; padding: 6px 8px; border-radius: 6px; }}

/* ── scroll ── */
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 4px 0; }}
QScrollBar::handle:vertical {{ background: {p['scroll']}; border-radius: 4px; min-height: 40px; }}
QScrollBar::handle:vertical:hover {{ background: {p['scroll_hover']}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
QScrollBar:horizontal {{ height: 0; }}

/* ── icon rail ── */
#Rail {{ background: {rail_bg}; border-right: {"none" if "rail_top" in p else "1px solid " + p['rail_border']}; }}
#RailBtn {{ background: transparent; border: none; border-radius: 12px; }}
#RailBtn:hover {{ background: {p['rail_hover']}; }}
#RailBtn:checked {{ background: {ACCENT}; }}
#RailVersion {{ color: {p['rail_hint']}; font-size: 9px; font-weight: 600; }}

/* ── top bar ── */
#TopBar {{ background: {p['bg']}; {"border-bottom: 1px solid " + p['border'] + ";" if light else ""} }}
#Search {{ background: {p['input']}; border: 1px solid {p['input_border']}; border-radius: 10px; padding: 8px 10px; font-size: 12px; color: {p['text']}; }}
#Search:focus {{ border-color: rgba(255,106,0,140); }}
#TopIconBtn {{ background: transparent; border: none; border-radius: 8px; }}
#TopIconBtn:hover {{ background: {p['surface2']}; }}

/* ── pages ── */
#Page {{ background: {p['bg']}; }}
#BannerTitle {{ color: {p['banner_title']}; font-size: 30px; font-weight: 800; background: transparent; }}
#BannerSub {{ color: {p['banner_sub']}; font-size: 13px; font-weight: 500; background: transparent; }}
#BannerKicker {{ color: {"#e45a00" if light else "#ff8a3d"}; font-size: 11px; font-weight: 800; letter-spacing: 2px; background: transparent; }}
#SectionTitle {{ color: {p['text']}; font-size: 20px; font-weight: 800; }}
#Muted {{ color: {p['muted']}; font-size: 11px; }}
#Hint {{ color: {p['hint']}; font-size: 11px; }}

#Chip {{ background: {p['surface2']}; border: none; border-radius: 8px; padding: 7px 16px; font-size: 11px; font-weight: 700; color: {p['text3']}; }}
#Chip:hover {{ background: {p['surface3']}; color: {p['text']}; }}
#Chip:checked {{ background: {ACCENT}; color: #ffffff; }}

#PrimaryBtn {{ background: {p['primary_bg']}; border: 1px solid {p['primary_border']}; border-radius: 9px; padding: 9px 18px; font-size: 12px; font-weight: 700; color: {p['primary_text']}; }}
#PrimaryBtn:hover {{ background: {p['primary_hover']}; }}
#PrimaryBtn:pressed {{ background: {p['primary_pressed']}; }}
#DarkBtn {{ background: {p['dark_btn_bg']}; border: 1px solid {p['dark_btn_border']}; border-radius: 9px; padding: 9px 16px; font-size: 12px; font-weight: 700; color: {p['dark_btn_text']}; }}
#DarkBtn:hover {{ background: {p['dark_btn_hover']}; }}
#GhostBtn {{ background: {p['surface2']}; border: 1px solid {p['border']}; border-radius: 9px; padding: 8px 16px; font-size: 12px; font-weight: 600; color: {p['text3']}; }}
#GhostBtn:hover {{ background: {p['surface3']}; color: {p['text']}; border-color: {p['border2']}; }}

/* ── right panel ── */
#SidePanel {{ background: {p['surface']}; border-radius: 16px; {card_border} }}
#PanelName {{ color: {p['text']}; font-size: 16px; font-weight: 800; }}
#PanelBy {{ color: {p['muted']}; font-size: 11px; font-style: italic; }}
#PanelDesc {{ color: {p['muted']}; font-size: 11px; }}
#Caption {{ color: {p['hint']}; font-size: 10px; font-weight: 800; letter-spacing: 1.5px; }}

/* ── control pill ── */
#PillBtn {{ background: {p['pill_btn']}; border: none; border-radius: 22px; }}
#PillBtn:hover {{ background: {p['pill_btn_hover']}; }}
#PillBtn:checked {{ background: {p.get('pill_btn_on', "rgba(255,106,0," + ("40" if light else "50") + ")")}; }}
#PillBtn[danger="true"]:checked {{ background: rgba(239,68,68,{"45" if light else "70"}); }}
#PowerBtn {{ background: {p['pill_btn']}; border: none; border-radius: 22px; }}
#PowerBtn:hover {{ background: {p['pill_btn_hover']}; }}
#PowerBtn[on="true"] {{ background: {p.get('pill_btn_on', "rgba(255,106,0," + ("40" if light else "55") + ")")}; }}
#MicBtn {{ border: 3px solid {p['mic_off_border']}; border-radius: 42px; background: qradialgradient(cx:0.5, cy:0.4, radius:0.7, fx:0.5, fy:0.3, stop:0 {p['mic_off0']}, stop:1 {p['mic_off1']}); }}
#MicBtn[on="true"] {{ border: 3px solid {p.get('mic_on_border', '#ffb27a')}; background: qradialgradient(cx:0.5, cy:0.4, radius:0.7, fx:0.5, fy:0.3, stop:0 {p.get('mic_on0', '#ff9a4d')}, stop:1 {p.get('mic_on1', '#ff5e00')}); }}

/* ── footer ── */
#Footer {{ background: transparent; }}
#Footer QComboBox {{ background: {p['footer_input']}; border: 1px solid {p['footer_input_border']}; color: {p['footer_input_text']}; }}
#Footer QComboBox:hover {{ border-color: rgba(255,106,0,120); }}
#FooterCaption {{ color: {p['footer_hint']}; font-size: 9px; font-weight: 800; letter-spacing: 1.5px; }}
#StatusTitle {{ color: {p['footer_text']}; font-size: 13px; font-weight: 800; }}
#StatusTitle[on="true"] {{ color: {p['footer_on']}; }}
#RecLabel {{ color: #ef4444; font-size: 11px; font-weight: 700; }}
#StatusSub {{ color: {p['footer_muted']}; font-size: 10px; }}
#FooterIconBtn {{ background: {p['footer_input']}; border: 1px solid {p['footer_input_border']}; border-radius: 9px; }}
#FooterIconBtn:hover {{ background: {p['footer_input_border']}; border-color: {ACCENT}; }}

QComboBox {{ background: {p['surface2'] if not light else p['input']}; border: 1px solid {p['border'] if not light else p['input_border']}; border-radius: 9px; padding: 7px 30px 7px 12px; font-size: 11px; color: {p['text2']}; }}
QComboBox:hover {{ border-color: {p['border2']}; }}
QComboBox:focus {{ border-color: rgba(255,106,0,140); }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox QAbstractItemView {{ background: {p['tooltip']}; border: 1px solid {p['border2']}; border-radius: 8px; padding: 4px; selection-background-color: rgba(255,106,0,{"35" if light else "60"}); selection-color: {p['text']}; color: {p['text2']}; outline: none; }}

/* ── settings ── */
#TabBtn {{ background: transparent; border: none; border-bottom: 2px solid transparent; padding: 10px 14px; font-size: 13px; font-weight: 600; color: {p['muted']}; }}
#TabBtn:hover {{ color: {p['text']}; }}
#TabBtn:checked {{ color: {ACCENT}; border-bottom: 2px solid {ACCENT}; }}
#TabLine {{ background: {p['border']}; }}
#SubTab {{ background: {p['surface2']}; border: none; border-radius: 9px; padding: 9px 16px; font-size: 12px; font-weight: 700; color: {p['text3']}; }}
#SubTab:hover {{ background: {p['surface3']}; }}
#SubTab:checked {{ background: rgba(255,106,0,{"28" if light else "40"}); color: {"#e45a00" if light else "#ff8a3d"}; }}
#Card {{ background: {p['surface']}; border-radius: 14px; {card_border} }}
#ModeCard {{ background: {p['surface']}; border: 1px solid {p['border']}; border-radius: 14px; text-align: left; }}
#ModeCard:hover {{ border-color: {p['border2']}; }}
#ModeCard:checked {{ border: 2px solid {ACCENT}; background: rgba(255,106,0,{"14" if light else "28"}); }}
#CardTitle {{ color: {p['text']}; font-size: 13px; font-weight: 700; }}
#RowLabel {{ color: {p['text2']}; font-size: 12px; font-weight: 500; }}
#RowLine {{ background: {p['border']}; }}
#ShortcutBtn {{ background: {p['surface2']}; border: 1px solid {p['border2']}; border-radius: 7px; padding: 5px 10px; font-size: 10px; font-weight: 700; color: {p['muted']}; }}
#ShortcutBtn:hover {{ border-color: {ACCENT}; color: {p['text']}; }}
#ShortcutBtn[bound="true"] {{ color: {p['text']}; background: {p['surface3']}; }}

/* ── dialogs ── */
QDialog#Dialog, QMessageBox, QMenu, QInputDialog {{ background: {p['tooltip'] if light else '#141417'}; }}
#DialogTitle {{ color: {p['text']}; font-size: 14px; font-weight: 700; }}
#CaptureBox {{ background: {p['surface'] if light else p['input']}; border: 1.5px dashed {ACCENT}; border-radius: 10px; color: {"#e45a00" if light else "#ff8a3d"}; font-size: 13px; font-weight: 700; }}
QMenu {{ border: 1px solid {p['border2']}; border-radius: 8px; padding: 4px; }}
QMenu::item {{ padding: 7px 18px 7px 12px; border-radius: 6px; font-size: 12px; }}
QMenu::item:selected {{ background: rgba(255,106,0,{"35" if light else "55"}); }}
QMessageBox QPushButton {{ background: {p['surface2']}; border: 1px solid {p['border']}; border-radius: 8px; padding: 6px 16px; min-width: 60px; }}
QLineEdit {{ background: {p['input']}; border: 1px solid {p['input_border']}; border-radius: 8px; padding: 7px 10px; }}
"""


def repolish(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()
