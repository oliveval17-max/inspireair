"""Thème visuel d'InspireAir : palette de l'icône (référence GUI) et feuille QSS.

Aucun widget ici : seulement des constantes, pour que toutes les vues
partagent exactement les mêmes couleurs.
"""
from __future__ import annotations

# --- Palette de référence (issue de l'icône baptisée, ROADMAP) -------------
BG_DEEP = "#0a1017"
BG_MID = "#16202e"
CARD = "#16202e"
CARD_HOVER = "#1b2a40"
CARD_BORDER = "#24344d"
TEXT = "#e8f0fa"
MUTED = "#8aa0b8"
AZUR = "#0ea5e9"
AZUR_LIGHT = "#67e8f9"

DARK_QSS = f"""
QMainWindow, QWidget {{ background-color: {BG_MID}; color: {TEXT}; }}
QLabel#Title {{ font-size: 22px; font-weight: 700; }}
QLabel#Tagline {{ color: {MUTED}; font-size: 14px; }}
QWidget#Breadcrumb {{ font-size: 13px; }}
QPushButton#CrumbButton {{
    border: none; background: transparent; color: {AZUR_LIGHT};
    font-size: 13px; padding: 0 2px;
}}
QPushButton#CrumbButton:hover {{ color: {TEXT}; text-decoration: underline; }}
QLabel#H2 {{ font-size: 17px; font-weight: 600; }}
QListWidget#Nav {{
    background-color: transparent; border: none; font-size: 15px;
    outline: none;
}}
QListWidget#Nav::item {{
    padding: 10px 14px; border-radius: 8px; margin: 2px 8px; color: {MUTED};
}}
QListWidget#Nav::item:selected {{ background-color: {CARD_HOVER}; color: {AZUR_LIGHT}; }}
QListWidget#Nav::item:hover {{ color: {TEXT}; }}
QFrame#Card {{
    background-color: {CARD}; border: 1px solid {CARD_BORDER};
    border-radius: 12px;
}}
QFrame#Card:hover {{ background-color: {CARD_HOVER}; border-color: {AZUR}; }}
QFrame#CardPlaceholder {{
    background-color: transparent; border: 1px dashed {CARD_BORDER};
    border-radius: 12px;
}}
QPushButton#ActionBig {{
    background-color: {AZUR}; color: #04121d; font-weight: 700;
    font-size: 16px; border: none; border-radius: 10px; padding: 12px 26px;
}}
QPushButton#ActionBig:disabled {{ background-color: #1d2a3f; color: #63788f; }}
QPushButton#ActionBig[variant="undo"] {{
    background-color: #a78bfa; color: #17102b; font-weight: 600;
}}
QPushButton#ActionBig[variant="undo"]:disabled {{ background-color: #2a2440; color: #7d6f9d; }}
QScrollArea {{ border: none; background: transparent; }}
QStatusBar {{ background-color: {BG_DEEP}; color: {MUTED}; }}
QPushButton#ModeButton {{
    background-color: {CARD_HOVER}; color: {AZUR_LIGHT}; font-weight: 600;
    border: 1px solid {CARD_BORDER}; border-radius: 10px; padding: 3px 14px;
}}
QPushButton#ModeButton:hover {{ border-color: {AZUR}; color: {TEXT}; }}
QPushButton#BlockChip {{
    background-color: transparent; color: {MUTED}; font-weight: 600;
    border: 1px solid #4f6178; border-radius: 10px; padding: 5px 14px; min-height: 16px;
}}
QPushButton#BlockChip:checked {{
    background-color: {AZUR}; color: #04121d; border-color: {AZUR};
}}
QPushButton#BlockChip:hover, QPushButton#BlockChip:focus {{ border-color: {AZUR_LIGHT}; }}
QPushButton#MesTranches {{
    background-color: {CARD}; color: {AZUR_LIGHT}; font-weight: 600;
    border: 1px solid {CARD_BORDER}; border-radius: 8px; padding: 8px 12px;
}}
QPushButton#MesTranches:hover {{ border-color: {AZUR}; }}
QPushButton#MesTranches:disabled {{
    background-color: {BG_MID}; color: #4f6178; border-color: #1c2735;
}}
QPushButton:disabled {{ color: #5b6b80; }}
QFrame#ConsoleBox {{
    border: 1px solid {CARD_BORDER}; border-radius: 12px;
    background-color: rgba(76, 201, 240, 0.04);
}}
QFrame#ConsoleBox QLabel {{ background: transparent; border: none; }}
QLabel#ConsoleBoxTitle {{
    color: {AZUR_LIGHT}; font-weight: 700; font-size: 12px; letter-spacing: 1px;
}}
"""


EQ_CURVE_YELLOW = "#ffd54a"  # continuité visuelle avec X-Air Edit (acté)
