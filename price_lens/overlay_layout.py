"""Shared corner layout for independent, screen-pixel annotations."""
from PySide6.QtCore import QRect

TRACKING_HEIGHT = 56
MIN_TRACKING_WIDTH = 200
PICKUP_HEIGHT = 26
PICKUP_KEY = 'item-pickups'
PICKUP_DETAIL_WIDTH = 244
PICKUP_COMPACT_WIDTH = 120



def tracking_rows(rows,bounds,guards=(),*,scale_x=None,scale_y=1.0):
    """Use the empty HUD corner, or stack above the HUD if it is too narrow.

    Guard rectangles are capture pixels; bounds and annotations are logical
    display coordinates. Never paint over a guard to then exempt it from checks.
    """
    game=QRect(*bounds);bottom=game.bottom()+1
    scale_x=scale_y if scale_x is None else scale_x
    lane=min(round(rect.left()*scale_x) for rect in guards)-game.left()-12 if guards else 0
    width=min(316,lane) if lane>=MIN_TRACKING_WIDTH else min(316,game.width()-8)
    reserve=44 if guards else 90
    if guards:
        top=min(round(rect.top()*scale_y) for rect in guards)
        # One measured status-row height also clears the chat/input strip.
        rim=max(8,max(rect.height() for rect in guards))
        reserve=max(reserve,bottom-top+round(rim*scale_y))
    offset=0 if lane>=MIN_TRACKING_WIDTH else reserve;placed=[]
    for row in reversed(rows):
        pickup = row.get('kind') == 'pickup'
        height = PICKUP_HEIGHT if pickup else TRACKING_HEIGHT
        compact = pickup and lane < PICKUP_DETAIL_WIDTH
        card_width = min(PICKUP_COMPACT_WIDTH, width) if compact else width
        if pickup and (card_width < PICKUP_COMPACT_WIDTH or offset + height + 8 > game.height()):
            continue
        card=dict(row,x=game.left()+4,y=game.bottom()-4,anchor='bottom_left',bounds=bounds,
                  left_offset=0,bottom_offset=offset,tracking_width=card_width,tracking_height=height)
        if pickup:
            card['pickup_compact'] = compact
        placed.append(card);offset+=height+2
    return list(reversed(placed))
