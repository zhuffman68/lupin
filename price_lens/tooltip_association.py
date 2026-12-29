"""Pixel proofs binding a native description to its inventory source cell."""
from collections import OrderedDict
from dataclasses import dataclass,field,replace
import hashlib

from PySide6.QtCore import QPoint,QRect
from PySide6.QtGui import QImage,QRegion

from .tooltip_source import TitleProof,capture_title
from .tooltip_geometry import verified_frame
from .inventory_pixels import InventoryHeader,same_cell


def association_state(value):
    if value is None:return 'normal'
    if not isinstance(value,dict):return 'rejected'
    state=value.get('state')
    return state if state in ('normal','inventory-primary') else 'rejected'


def _rect(value,image):
    if not isinstance(value,dict):return None
    parts=[value.get(k) for k in ('x','y','width','height')]
    if any(type(v) is not int for v in parts) or parts[2]<=0 or parts[3]<=0:return None
    if any(abs(v)>32768 for v in parts):return None
    rect=QRect(*parts)
    return rect if image.rect().contains(rect) else None


def _fingerprint(image,rect):
    pixels=image.copy(rect).convertToFormat(QImage.Format.Format_RGBA8888)
    return hashlib.blake2b(pixels.constBits(),digest_size=12).digest()


def _point(value):
    if isinstance(value,dict):value=(value.get('x'),value.get('y'))
    if not isinstance(value,(tuple,list)) or len(value)!=2 or any(type(v) is not int for v in value):return None
    return tuple(value)


def _pixels(image,rect):
    patch=image.copy(rect).convertToFormat(QImage.Format.Format_RGBA8888)
    return bytes(patch.constBits())


def _guard_regions(rect,source):
    """Exclude only a header's rounded top corners, never its interior."""
    if (rect.x()!=source.x() or rect.y()!=source.y() or rect.width()!=source.width()
            or not 12<=rect.height()<=source.height()/3):return (rect,)
    corner=max(2,min(6,round(source.width()/207*2)))
    if rect.width()<=corner*2 or rect.height()<=corner:return (rect,)
    return (QRect(rect.x()+corner,rect.y(),rect.width()-corner*2,rect.height()),
            QRect(rect.x(),rect.y()+corner,corner,rect.height()-corner),
            QRect(rect.right()-corner+1,rect.y()+corner,corner,rect.height()-corner))


# Three short palm scanlines and three black outline points per 1x animation
# phase. Verify the captured pixels at the actual hotspot before exposing any
# part of the normal cursor rectangle. No inference from pointer position alone.
_ICE = bytes.fromhex('ddffffff')
_LIGHT = bytes.fromhex('ddeeeeff')
_MID = bytes.fromhex('bbddddff')
_SHADE = bytes.fromhex('99bbccff')
_HAND_CONTOURS = {
    (_SHADE*3, _MID+_SHADE*2, _ICE*2+_LIGHT): ((-4,1),(3,15),(11,18)),
    (_MID*3, _LIGHT+_MID*2, _LIGHT+_ICE*2): ((-4,3),(4,15),(11,19)),
    (_ICE+_LIGHT*2,)*3: ((0,1),(20,16),(11,21)),
}


def _visible_hand(image,slot,point,exclude):
    """Locate a unique 1x native hand within eight pixels of its OS hotspot."""
    if point is None or slot.width()!=32 or slot.height()!=32:return None
    x,y=point
    candidates=slot.intersected(QRect(x-8,y-8,17,17))
    if candidates.isEmpty():return None
    patch=candidates.adjusted(-4,0,20,21)
    if not image.rect().contains(patch):return None
    pixels=_pixels(image,patch)
    stride=4*patch.width()
    def sample(x,y,n=1):
        offset=y*stride+x*4
        return pixels[offset:offset+4*n]
    found=None
    for dy in range(candidates.height()):
        for dx in range(4,candidates.width()+4):
            if sample(dx+9,dy+3) not in (_SHADE,_MID,_ICE):continue
            ink=_HAND_CONTOURS.get(tuple(sample(dx+9,dy+v,3) for v in (3,9,13)))
            if not ink or any(sample(dx+u,dy+v)!=b'\x00\x00\x00\xff' for u,v in ink):continue
            hand=QRect(patch.x()+dx-6,patch.y()+dy-7,28,30)
            if found is not None or any(hand.intersects(mask) for mask in exclude):return None
            found=hand.translated(-slot.x(),-slot.y())
    return found


def _hand_mask(pixels, cursor):
    """Return a smaller occlusion only for a verified native hand in a 32px cell."""
    x,y=cursor.x()+6,cursor.y()+7
    if cursor.width()!=32 or cursor.height()!=37 or not (4<=x<=11 and 0<=y<=10):
        return None
    def sample(dx,dy,size=1):
        offset=((y+dy)*32+x+dx)*4
        return pixels[offset:offset+size*4]
    outline=_HAND_CONTOURS.get(tuple(sample(9,dy,3) for dy in (3,9,13)))
    if not outline or any(sample(dx,dy)!=b'\x00\x00\x00\xff' for dx,dy in outline):
        return None
    # All three silhouettes fit this envelope, including their black fringe.
    # Keep the lower-left corner available for the ordinary cell comparison.
    return QRegion(cursor.x(),cursor.y(),28,30).subtracted(QRegion(cursor.x(),cursor.y()+25,8,5))


@dataclass(frozen=True)
class TooltipAssociation:
    token: str
    source: QRect
    slot: QRect
    panel: QRect
    comparison: QRect | None
    source_kind: str
    layout: str
    read_pointer: tuple | None
    cursor: QRect | None
    slot_pixels: bytes
    regions: tuple
    fingerprints: tuple
    title: TitleProof | None = None
    frame_caps: tuple = ()
    header: InventoryHeader | None = None
    panel_pointer: tuple | None = None
    frame_right_trims: tuple = ()
    captured_hand: QRect | None = None
    _matches_cache: OrderedDict = field(default_factory=OrderedDict,init=False,repr=False,compare=False)

    @classmethod
    def from_result(cls,result,image,pointer=None):
        """Reuse the reader's immutable proof; decode direct legacy readings."""
        if '_tooltip_context' in result:
            proof=result['_tooltip_context']
            return proof if isinstance(proof,cls) else None
        tooltip=result.get('tooltip')
        return cls.read(result.get('tooltipAssociation'),tooltip.get('found') if isinstance(tooltip,dict) else None,
                        image,pointer=pointer,game_area=result.get('gameArea'))

    @classmethod
    def read(cls,value,found,image,pointer=None,*,exclude=(),game_area=None):
        if association_state(value)!='inventory-primary' or not isinstance(found,dict) or image.isNull():return None
        exclude=tuple(exclude)
        if len(exclude)>64 or any(not isinstance(rect,QRect) for rect in exclude):return None
        token=value.get('token')
        if not isinstance(token,str) or not 1<=len(token)<=512:return None
        source=_rect(value.get('source'),image);slot=_rect(value.get('slot'),image)
        panel=_rect(value.get('panel'),image);name=_rect(found.get('area'),image)
        if source is None or slot is None or panel is None or name is None:return None
        if not source.contains(slot) or not panel.contains(name):return None
        version=value.get('version',1)
        if type(version) is not int or version not in (1,2,3):return None
        comparison=None
        source_kind=value.get('sourceKind','inventory')
        layout=value.get('layout','legacy')
        if source_kind!='inventory':return None
        if version>=2 and layout=='primary-left':
            comparison=_rect(value.get('comparison'),image)
            if comparison is None or layout!='primary-left':return None
            # Native association establishes the horizontal pair's role. An
            # inconsistent IPC rectangle must never turn that into a union or
            # move a comparison's title into the primary panel.
            if panel.right()>=comparison.left() or panel.intersects(comparison):return None
        elif version==3:
            if layout!='single' or value.get('comparison') is not None:return None
        elif version==2 or layout not in ('legacy','primary-left'):return None
        read_pointer=_point(value.get('pointer',pointer))
        cursor=_rect(value.get('cursor'),image) if value.get('cursor') is not None else None
        if version>=2:
            if read_pointer is None or cursor is None or not slot.contains(QPoint(*read_pointer)):return None
            if panel.contains(QPoint(*read_pointer)) or comparison is not None and comparison.contains(QPoint(*read_pointer)):return None
            if not cursor.contains(QPoint(*read_pointer)) or not cursor.intersects(slot):return None
            if cursor.width()>slot.width()*2 or cursor.height()>slot.height()*2:return None
        elif cursor is not None and read_pointer is None:return None
        guards=value.get('guards')
        if not isinstance(guards,list) or not 1<=len(guards)<=12:return None
        caps=();trims=();header_proof=None
        if version==3:
            caps=value.get('frameCaps')
            frames=(panel,comparison) if comparison is not None else (panel,)
            if (not isinstance(caps,list) or len(caps)!=len(frames)
                    or any(type(v) is not bool for v in caps) or not any(caps)):return None
            header=QRect(source.x(),source.y(),source.width(),round(45*source.width()/207))
            if not any(_rect(value,image)==header for value in guards):return None
            trims=value.get('frameRightTrims',[0]*len(frames))
            if (not isinstance(trims,list) or len(trims)!=len(frames)
                    or any(type(trim) is not int or not 0<=trim<=5 for trim in trims)):return None
            if any(trims):
                bounds=_rect(game_area,image) if game_area is not None else image.rect()
                if ('sourceTab' not in value or bounds is None
                        or any(trim and (rect.right()!=bounds.right() or not bounds.contains(rect))
                               for rect,trim in zip(frames,trims))):return None
            if any(not verified_frame(image,rect,scale=source.width()/207,cap=cap,
                                      exclude=exclude,right_trim=trim)
                   for rect,cap,trim in zip(frames,caps,trims)):return None
            caps=tuple(caps)
            trims=tuple(trims)
            if 'sourceTab' in value:
                header_proof=InventoryHeader.capture(image,source,value['sourceTab'])
                if header_proof is None:return None
        # A stationary pointer and unchanged equipped title do not prove that
        # the inventory cell still contains the item previously associated.
        # Compare its pixels separately, excluding only the old/new captured
        # cursor footprints. An exact slot hash would flicker on hand motion.
        regions=[name]
        for guard in guards:
            rect=_rect(guard,image)
            if rect is None:return None
            if rect==slot:continue
            if header_proof is not None and rect==QRect(*header_proof.rect):continue
            for part in _guard_regions(rect,source):
                if part not in regions:regions.append(part)
        header_pixels=(header_proof.rect[2]*header_proof.rect[3]) if header_proof is not None else 0
        if slot.width()*slot.height()+sum(rect.width()*rect.height() for rect in regions)+header_pixels>131072:return None
        title=capture_title(image,name,panel=panel,pointer=read_pointer,exclude=exclude)
        if title is None:return None
        return cls(token,source,slot,panel,comparison,source_kind,layout,
                   read_pointer,cursor,_pixels(image,slot),tuple(regions),
                      tuple(_fingerprint(image,r) for r in regions),title,caps,header_proof,
                   frame_right_trims=trims,
                   captured_hand=(_visible_hand(image,slot,read_pointer,exclude)
                       if header_proof and title and source.width()==207 else None))

    def contains_pointer(self,pointer):
        pointer=_point(pointer)
        if pointer is None:return False
        point=QPoint(*pointer)
        return self.source.contains(point) and self.slot.contains(point)

    def _slot_matches(self,image,pointer,exclude=()):
        current=_pixels(image,self.slot)
        if self.cursor is None or self.read_pointer is None:return current==self.slot_pixels
        point=_point(pointer)
        if point is None:return False
        local=QRect(0,0,self.slot.width(),self.slot.height())
        before=self.cursor.translated(-self.slot.x(),-self.slot.y())
        after=before.translated(point[0]-self.read_pointer[0],point[1]-self.read_pointer[1])
        visible=QRegion(local).subtracted(QRegion(before)).subtracted(QRegion(after))
        if self.header is not None:
            # The ordinary rectangle can cover the entire interior. Shrink it
            # only when both hands are visible. Exposed pixels still need the
            # same cell check, including the independently verified gold rim.
            inner=QRect(2,2,28,28)
            if (self.source.width()==207 and local==QRect(0,0,32,32) and self.title is not None
                    and before==QRect(self.read_pointer[0]-self.slot.x()-6,
                                      self.read_pointer[1]-self.slot.y()-7,32,37)
                    and sum(r.width()*r.height() for r in visible.intersected(inner))<16
                    and not any(self.slot.intersects(rect) for rect in exclude)
                    and not any(self.slot.intersects(QRect(*rect)) for rect in self.title.exclude)):
                first=_hand_mask(self.slot_pixels,before)
                last=_hand_mask(current,after)
                if first is not None and last is not None:
                    visible=QRegion(local).subtracted(first).subtracted(last)
                    if sum(r.width()*r.height() for r in visible.intersected(inner))<16:
                        return False
            if same_cell(self.slot_pixels,current,self.slot.width(),self.slot.height(),visible,self.source.width()/207):
                return True
            # The OS cursor report can lead a captured hand during movement.
            # Retry only with independently measured hands in the same slot.
            # Replace the estimate instead of expanding the excluded region.
            if (self.captured_hand is None or self.title is None or not self.contains_pointer(point)
                    or any(self.slot.intersects(r) for r in exclude)
                    or any(self.slot.intersects(QRect(*r)) for r in self.title.exclude)):
                return False
            hand=_visible_hand(image,self.slot,point,exclude)
            if hand is None or (before.contains(self.captured_hand) and after.contains(hand)):return False
            measured=QRegion(local).subtracted(self.captured_hand).subtracted(hand)
            return same_cell(self.slot_pixels,current,32,32,measured,1)
        # The rectangular cursor envelope is deliberately conservative. Near
        # a cell edge it can leave a narrow, fully exposed strip below 10% of
        # the cell. Require a scaled 4x4 block's worth of exact visible pixels
        # alongside the independent header/frame/title proofs instead.
        minimum=max(16,round(16*(self.source.width()/207)**2))
        if sum(r.width()*r.height() for r in visible)<minimum:return False
        # Apply the coverage rule even when one animation frame happens to be
        # byte-identical, so a wholly hidden cell cannot alternate authority.
        if current==self.slot_pixels:return True
        stride=self.slot.width()*4
        for rect in visible:
            for row in range(rect.top(),rect.bottom()+1):
                begin=row*stride+rect.left()*4;end=begin+rect.width()*4
                if current[begin:end]!=self.slot_pixels[begin:end]:return False
        return True

    def matches(self,image,pointer,*,exclude=()):
        if not self.contains_pointer(pointer) or image.isNull():return False
        exclude=tuple(exclude)
        if len(exclude)>64 or any(not isinstance(rect,QRect) for rect in exclude):return False
        # Capture owns immutable QImages. Qt changes cacheKey on a pixel edit or
        # detach, so a different capture, pointer or paint mask cannot reuse a
        # previous decision. Bound this to the submitted/current frames' checks.
        key=(image.cacheKey(),_point(pointer),tuple(rect.getRect() for rect in exclude))
        cached=self._matches_cache.get(key)
        if cached is not None:return cached[0]
        result=self._matches_current(image,pointer,exclude)
        self._matches_cache[key]=result
        while len(self._matches_cache)>4:self._matches_cache.popitem(last=False)
        return result[0]

    def failure_reason(self,image,pointer,*,exclude=()):
        """Fixed diagnostic stage from the same cached decision, never OCR text."""
        if not self.contains_pointer(pointer):return 'pointer'
        if image.isNull():return 'bounds'
        exclude=tuple(exclude)
        if len(exclude)>64 or any(not isinstance(rect,QRect) for rect in exclude):return 'masks'
        if self.matches(image,pointer,exclude=exclude):return None
        key=(image.cacheKey(),_point(pointer),tuple(rect.getRect() for rect in exclude))
        return self._matches_cache[key][1]

    def at_current_position(self,image,pointer,*,exclude=()):
        """Reanchor only the same source-bound title on current native frames."""
        exclude=tuple(exclude)
        if len(exclude)>64 or any(not isinstance(rect,QRect) for rect in exclude):return None
        point=_point(pointer);anchor=self.panel_pointer or self.read_pointer
        if self.matches(image,pointer,exclude=exclude):
            return self if point==anchor else replace(self,panel_pointer=point)
        if (point is None or anchor is None or self.header is None or self.title is None
                or not self.contains_pointer(point)):return None
        # Legacy guards may contain unclassified popup pixels. Only the modern
        # separately checked source/header/title/frame family can move this way.
        if any(rect.intersects(frame) for rect in self.regions[1:]
               for frame in (self.panel,*((self.comparison,) if self.comparison is not None else ()))):return None
        dx,dy=point[0]-anchor[0],point[1]-anchor[1]
        offsets=list(dict.fromkeys(((dx,dy),(dx,0),(0,dy),(0,0))))
        if not self._source_current(image,point,exclude)[0]:return None
        scale=self.source.width()/207
        # Native panels can clamp independently at an edge. Check at most
        # four positions per pane, sharing the source/header work; do not run
        # a full source/title proof for every combination of their positions.
        comparison_frames={}
        for x,y in offsets:
            trim=self.frame_right_trims[0]
            if trim and x:continue
            panel=self.panel.translated(x,y)
            if panel.contains(QPoint(*point)):continue
            if not verified_frame(image,panel,scale=scale,cap=self.frame_caps[0],
                                  exclude=exclude,right_trim=trim):continue
            title=replace(self.title,rect=QRect(*self.title.rect).translated(x,y).getRect(),
                          panel=panel.getRect(),
                          pointer=(self.title.pointer[0]+x,self.title.pointer[1]+y) if self.title.pointer else None,
                          exclude=tuple(QRect(*r).translated(x,y).getRect() for r in self.title.exclude))
            if not title.matches(image,panel=panel,pointer=point,antialias=True,exclude=exclude):continue
            # Prefer their shared movement. The fallback remains a nearby
            # horizontal pair with overlapping bodies, never a role swap or
            # a distant frame. Only this already proved item can be retained.
            comparison=None
            if self.comparison is not None:
                trim=self.frame_right_trims[1]
                for offset in dict.fromkeys(((x,y),*offsets)):
                    if trim and offset[0]:continue
                    rect=self.comparison.translated(*offset)
                    if (rect.contains(QPoint(*point)) or not 0<=rect.left()-panel.right()-1<=8*scale
                            or min(rect.bottom(),panel.bottom())-max(rect.top(),panel.top())+1
                                <min(rect.height(),panel.height())/2):continue
                    if offset not in comparison_frames:
                        comparison_frames[offset]=verified_frame(image,rect,scale=scale,
                                                                cap=self.frame_caps[1],exclude=exclude,
                                                                right_trim=trim)
                    if comparison_frames[offset]:comparison=rect;break
            if self.comparison is not None and comparison is None:continue
            candidate=replace(self,panel=panel,comparison=comparison,title=title,
                              regions=(self.regions[0].translated(x,y),*self.regions[1:]),panel_pointer=point)
            # Every constituent has just been checked against this exact owned
            # frame, pointer and masks. Reuse that decision downstream rather
            # than immediately repeating source/header/title/frame work.
            key=(image.cacheKey(),point,tuple(rect.getRect() for rect in exclude))
            candidate._matches_cache[key]=(True,None)
            return candidate
        return None

    def _source_current(self,image,pointer,exclude=()):
        if any(not image.rect().contains(rect) for rect in (self.source,self.slot)):return False,'bounds'
        if not self._slot_matches(image,pointer,exclude):return False,'cell'
        if self.header is not None and not self.header.matches(image):return False,'header'
        if not all(image.rect().contains(rect) and _fingerprint(image,rect)==proof
                   for rect,proof in zip(self.regions[1:],self.fingerprints[1:])):return False,'guard'
        return True,None

    def _matches_current(self,image,pointer,exclude):
        if any(not image.rect().contains(rect) for rect in
               (self.source,self.slot,self.panel,*((self.comparison,) if self.comparison is not None else ()))):return False,'bounds'
        frames=(self.panel,self.comparison) if self.comparison is not None else (self.panel,)
        if any(rect.contains(QPoint(*_point(pointer))) for rect in frames):return False,'pointer'
        valid,reason=self._source_current(image,pointer,exclude)
        if not valid:return False,reason
        if not all(verified_frame(image,rect,scale=self.source.width()/207,cap=cap,
                                  exclude=exclude,right_trim=trim)
                   for rect,cap,trim in zip(frames,self.frame_caps,self.frame_right_trims)):return False,'frame'
        if not (self.title.matches(image,panel=self.panel,pointer=pointer,antialias=True,exclude=exclude) if self.title is not None
                else _fingerprint(image,self.regions[0])==self.fingerprints[0]):return False,'title'
        return True,None
