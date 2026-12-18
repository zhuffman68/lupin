"""Extra training samples share one OS frame and never become display frames."""
from dataclasses import dataclass
from PySide6.QtCore import QRect, QPoint
from PySide6.QtGui import QImage


@dataclass(frozen=True)
class PickupRegions:
    revision: int
    dimensions: tuple
    boxes: tuple

    @classmethod
    def parse(cls, request):
        if not isinstance(request, dict):
            return None
        revision, dimensions, boxes = (request.get(key) for key in ('revision','dimensions','boxes'))
        if (type(revision) is not int or revision < 1 or not isinstance(dimensions, list)
                or len(dimensions)!=2 or any(type(n) is not int or not 0<n<=16384 for n in dimensions)
                or not isinstance(boxes,list) or len(boxes)!=4):
            return None
        screen = QRect(0,0,*dimensions)
        for box, (max_w,max_h) in zip(boxes, ((640,300),(512,64),(256,128),(256,128))):
            if (not isinstance(box,list) or len(box)!=4
                    or any(type(n) is not int or not 0<=n<=16384 for n in box)
                    or not 0<box[2]<=max_w or not 0<box[3]<=max_h
                    or not screen.contains(QRect(*box))):
                return None
        return cls(revision,tuple(dimensions),tuple(QRect(*box) for box in boxes))

    @property
    def byte_count(self):
        return sum(box.width()*box.height()*4 for box in self.boxes)

    def pack(self, image, origin=QPoint()):
        bounds = image.rect().translated(origin)
        if any(not bounds.contains(box) for box in self.boxes):
            return None
        chunks = []
        for box in self.boxes:
            tile = image.copy(box.translated(-origin)).convertToFormat(QImage.Format.Format_RGBA8888)
            if tile.isNull():
                return None
            chunks.append(bytes(tile.constBits()))
        return b''.join(chunks)

    def unpack(self, pixels):
        if len(pixels) != self.byte_count:
            return None
        offset=0
        tiles=[]
        for box in self.boxes:
            end=offset+4*box.width()*box.height()
            tiles.append(QImage(memoryview(pixels)[offset:end],box.width(),box.height(),
                                QImage.Format.Format_RGBA8888).copy())
            offset=end
        return tiles
