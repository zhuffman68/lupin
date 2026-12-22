"""Shared visual metrics for live price cards and painted session rows."""
from PySide6.QtCore import QRect
from .ui_components import mesos

HEIGHT = 60
GAP = 6
PADDING = 11
ICON = 42
ART = 32
SPACE = 8
STAR = 32
NAME_PX = 13
CAPTION_PX = 11
GOLD = '#e8c88f'
MUTED = '#a8b8cc'
NAME = '#e1e7ef'
HEADING = 'font-size:12px;font-weight:600;color:#b8c7da'


def price_text(value):
    return mesos(value) + (' mesos' if value is not None else '')


def price_size(value):
    return 14 if len(mesos(value)) >= 12 else 17


def price_width(value):
    return 148 if len(mesos(value)) >= 10 else 118


def star_rect(bounds):
    return QRect(bounds.x()+bounds.width()-PADDING-STAR, bounds.y()+(HEIGHT-STAR)//2, STAR, STAR)


def image_rect(bounds):
    return QRect(bounds.x()+PADDING, bounds.y()+(HEIGHT-ICON)//2, ICON, ICON)
