"""Keep the log's coordinate system intact when a window clips its margins."""
from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter


@dataclass(frozen=True)
class PickupMask:
    left: int = 0
    top: int = 0

    @classmethod
    def for_area(cls, area, exclusions):
        # Keep a clear right-hand lane wide enough for ordinary receipts and
        # the lower two thirds of the crop. The entire newest stack may be
        # hidden if a window crosses that lane. Revoke the read in that case.
        left = top = 0
        for rect in exclusions:
            cut = area.intersected(rect)
            if cut.isEmpty():
                continue
            if area.right()-cut.right() >= 304:
                left = max(left, cut.right()-area.x()+4)
            elif cut.bottom()-area.y()+4 <= area.height()//3:
                top = max(top, cut.bottom()-area.y()+4)
            else:
                return None
        return cls(left, top)

    def apply(self, image):
        if not (self.left or self.top):
            return
        painter = QPainter(image)
        painter.fillRect(0, 0, self.left, image.height(), Qt.GlobalColor.black)
        painter.fillRect(0, 0, image.width(), self.top, Qt.GlobalColor.black)
        painter.end()

    def filter(self, payload):
        if not (self.left or self.top) or not isinstance(payload, dict):
            return payload
        rows = payload.get('lines')
        if not isinstance(rows, list) or len(rows) > 24:
            return payload
        clear = []
        for row in rows:
            rect = row.get('screenRect', row.get('rect')) if isinstance(row, dict) else None
            if not isinstance(rect, dict):
                continue
            x, y = rect.get('x'), rect.get('y')
            # Preserve the same clear 15-column separation as the native
            # reader. A clipped item name cannot become a shorter receipt.
            if (type(x) is int and type(y) is int and
                    (not self.left or x >= self.left + 15) and
                    (not self.top or y >= self.top + 3)):
                clear.append(row)
        if len(clear) == len(rows) and (clear or not self.top):
            return payload
        return dict(payload, lines=clear, partial=True,
                    state='readable' if any(r.get('kind') != 'unknown' for r in clear) else 'unreadable')
