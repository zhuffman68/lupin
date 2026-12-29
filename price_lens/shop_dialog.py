"""Screen-pixel detection and presentation state for Classic's shop price form."""
from dataclasses import dataclass,field
from itertools import combinations
import time

import numpy as np
from PySide6.QtCore import QRect
from PySide6.QtGui import QImage
from .pixel_components import colour_components as _colour_components
from .shop_source import cursor_rectangle


def _runs(values,gap=0):
    groups=[]
    for value in values:
        value=int(value)
        if not groups or value>groups[-1][1]+gap+1:groups.append([value,value])
        else:groups[-1][1]=value
    return groups


def _exposed_form_structure(image,rect,exclude):
    """A caption and connected left/bottom frame when our paint hides controls."""
    patch=image.copy(rect).convertToFormat(QImage.Format.Format_RGBA8888)
    rows=np.frombuffer(patch.constBits(),np.uint8).reshape(patch.height(),patch.bytesPerLine())
    rgb=rows[:,:patch.width()*4].reshape(patch.height(),patch.width(),4)[:,:,:3].astype(np.int16)
    visible=np.ones(rgb.shape[:2],dtype=bool);s=rect.width()/232
    for hidden in exclude:
        part=rect.intersected(hidden.adjusted(-1,-1,1,1))
        if not part.isEmpty():visible[part.top()-rect.top():part.bottom()-rect.top()+1,
            part.left()-rect.left():part.right()-rect.left()+1]=False
    def region(x,y,w,h):
        return (slice(round(y*s),round((y+h)*s)),slice(round(x*s),round((x+w)*s)))
    caption=region(6,5,79,13)
    if int(((rgb[caption].max(2)<150)&visible[caption]).sum())<max(12,round(24*s*s)):return False
    left=region(0,18,5,113);bottom=region(6,134,220,5)
    for key,axis in ((left,1),(bottom,0)):
        colors=rgb[key];shown=visible[key]
        known=shown.sum(axis=axis)>=max(2,round(3*s))
        if int(known.sum())<max(12,round(20*s)):return False
        low=np.where(shown[:,:,None],colors,32767).min(axis=axis)
        high=np.where(shown[:,:,None],colors,-32768).max(axis=axis)
        strokes=(high-low).max(axis=1)>=24
        if int((strokes&known).sum())<int(known.sum())*.6:return False
    return True


def _field_paper(colors, index):
    white=(colors.min(axis=2)>=220)&(colors.max(axis=2)-colors.min(axis=2)<45)
    if index!=2:return white
    # With "Sell in bundle" unchecked, the last field is disabled.
    disabled=np.all(np.abs(colors-(201,207,212))<=9,axis=2)
    return white|disabled


def _form_controls(image,rect,exclude,inputs,buttons):
    if any(cue is False for cue in buttons):return False
    if not any(cue is True for cue in inputs) and not all(cue is None for cue in inputs):return False
    if any(cue is True for cue in inputs) and all(cue is True for cue in buttons):return True
    # Unknown is permitted only for control pixels covered by known Lupin
    # rectangles, with independent caption and connected native frame evidence.
    return _exposed_form_structure(image,rect,exclude)


def _search_area(image,shop,exclude=()):
    scale=max(.65,min(2.1,shop.width()/199))
    # A form may touch the far end of a 350-pixel label, or just its first/last
    # row. Include the complete form beyond that intersection to read controls.
    roi=shop.adjusted(-round(20*scale),-round(160*scale),round(606*scale),round(160*scale))
    # The canvas clamps prices at the right edge. A label can end up
    # left of its shop, especially at reduced game scales. Include one
    # form either side of the actual price column, still local to the list.
    for box in exclude:
        if (box.bottom()<shop.top() or box.top()>shop.bottom()
                or box.left()>shop.right()+round(80*scale)
                or box.right()<shop.right()-round(30*scale)):continue
        roi.setLeft(min(roi.left(),max(shop.right()-round(720*scale),box.left()-round(232*scale))))
        roi.setRight(max(roi.right(),min(shop.right()+round(850*scale),box.right()+round(232*scale))))
    roi=roi.intersected(image.rect())
    return roi if not roi.isEmpty() and roi.width()*roi.height()<=2_500_000 else None


def price_entry_dialog(image,shop,exclude=(),*,recover_fragments=False,search_labels=()):
    """Require native form structure and exposed controls or proven own occlusion.

    All evidence comes from exposed pixels beside an independently known shop.
    Opaque Lupin annotations cannot provide or refute the native dialog's cues.
    """
    if image is None or image.isNull() or not isinstance(shop,QRect) or shop.isEmpty():return None
    scale=max(.65,min(2.1,shop.width()/199))
    roi=_search_area(image,shop,exclude or search_labels)
    if roi is None:return None
    patch=image.copy(roi).convertToFormat(QImage.Format.Format_RGBA8888)
    rgb=np.frombuffer(patch.constBits(),dtype=np.uint8).reshape(patch.height(),patch.bytesPerLine())
    rgb=rgb[:,:patch.width()*4].reshape(patch.height(),patch.width(),4)[:,:,:3].astype(np.int16)
    visible=np.ones(rgb.shape[:2],dtype=bool)
    for hidden in exclude:
        part=roi.intersected(hidden.adjusted(-1,-1,1,1))
        if not part.isEmpty():visible[part.y()-roi.y():part.bottom()-roi.y()+1,part.x()-roi.x():part.right()-roi.x()+1]=False
    r,g,b=rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
    pink=(r>=150)&(r-g>=35)&(b-g>=15)&(b<=220)&(g>=45)&(g<=165)&visible
    rows=_runs(np.flatnonzero(pink.sum(axis=1)>=max(12,round(20*scale))),gap=max(1,round(2*scale)))
    bands=[]
    for top,bottom in rows:
        height=bottom-top+1
        if not 9*scale<=height<=20*scale:continue
        for left,right in _runs(np.flatnonzero(pink[top:bottom+1].sum(axis=0)>=height*.25),gap=max(1,round(scale))):
            if 45*scale<=right-left+1<=125*scale:bands.append((left,top,right,bottom))
    bands.sort(key=lambda band:(band[1],band[0]))

    def evidence(rect,predicate,minimum=24,fraction=.65,control=False):
        part=rect.intersected(roi)
        if part!=rect:return False
        yy=slice(part.y()-roi.y(),part.bottom()-roi.y()+1)
        xx=slice(part.x()-roi.x(),part.right()-roi.x()+1)
        exposed=visible[yy,xx];count=int(exposed.sum())
        if control and count<max(minimum,rect.width()*rect.height()*.2):return None
        return count>=minimum and int((predicate(rgb[yy,xx])&exposed).sum())>=count*fraction

    neutral=lambda colors:(colors.min(axis=2)>=220)&(colors.max(axis=2)-colors.min(axis=2)<45)
    orange=lambda colors:(colors[:,:,0]>=190)&(colors[:,:,0]-colors[:,:,1]>=25)&(colors[:,:,1]-colors[:,:,2]>=12)
    for first in bands[:24]:
        left,top,_,_=first
        followers=[band for band in bands if abs(band[0]-left)<=3*scale and band[1]>top]
        for second in followers:
            pitch=second[1]-top;s=pitch/20
            if not .65<=s<=2.1 or abs(s-scale)>scale*.12:continue
            third=next((band for band in followers if abs(band[1]-(top+2*pitch))<=2*scale),None)
            if third is None:continue
            rect=QRect(roi.x()+left-round(6*s),roi.y()+top-round(27*s),round(232*s),round(139*s))
            if not image.rect().contains(rect):continue
            # Do not anchor the frame to the edge of a mask cutting through
            # its pink column. Recover the true origin from the exposed side.
            if exclude and left and not visible[top:first[3]+1,left-1].any():continue
            def at(x,y,w,h):return QRect(rect.x()+round(x*s),rect.y()+round(y*s),round(w*s),round(h*s))
            if not evidence(at(5,4,220,13),neutral,minimum=round(30*s*s),fraction=.6):continue
            inputs=[evidence(at(118,29+20*i,104,12),lambda a:_field_paper(a,i),minimum=round(30*s*s),fraction=.75,control=True) for i in range(3)]
            buttons=[evidence(at(x,118,40,12),orange,minimum=round(20*s*s),fraction=.35,control=True) for x in (132,182)]
            if not _form_controls(image,rect,exclude,inputs,buttons):continue
            if not evidence(rect.adjusted(round(4*s),round(4*s),-round(4*s),-round(4*s)),
                            lambda colors:(colors.max(axis=2)>=190)&(colors.max(axis=2)-colors.min(axis=2)<90),
                            minimum=round(180*s*s),fraction=.6):continue
            return rect
    if exclude and not visible.all():
        # The form can open under several prices at once. Neither the shop
        # origin nor a previous sighting gives its position on this frame.
        found=_exposed_side(image,shop,exclude,roi,rgb,visible,pink)
        if found is not None:return found
    if recover_fragments and exclude:
        return _form_from_footer(image,shop,exclude,None,raster=(roi,rgb,visible,pink))
    return None


def _exposed_side(image,shop,exclude,roi,rgb,visible,pink):
    """Find a native column beside the label stack, never through our pixels."""
    scale=max(.65,min(2.1,shop.width()/199))
    w,h=round(232*scale),round(139*scale)
    pitch=round(20*scale)
    if roi.width()<w or roi.height()<h:return None
    # Each field ends with a black vertical stroke, white paper to its
    # left and lighter trim to its right. Sample the same exposed edge on
    # all three fields before examining any individual proposed rectangle.
    gap=max(1,round(2*scale))
    edge=((rgb[:,gap:-gap,1]<65)&(rgb[:,:-2*gap,1]>=196)&(rgb[:,2*gap:,1]>140)
          &visible[:,gap:-gap]&visible[:,:-2*gap]&visible[:,2*gap:])
    repeated=edge[:-2*pitch]&edge[pitch:-pitch]&edge[2*pitch:]
    columns=np.flatnonzero(repeated.sum(0)>=max(5,round(9*scale)))
    # Bound refinements even on a noisy background.
    budget=8
    for column in columns[:12]:
        for top,end in _runs(np.flatnonzero(repeated[:,column]),gap=1)[:6]:
            if not 8*scale<=end-top+1<=19*scale:continue
            if budget<=0:break
            budget-=1
            left=column+gap-round(224*scale)
            y=top-round(28*scale)
            for dx in (0,-1,1,-2,2):
                for dy in (0,-1,1,-2,2):
                    rect=QRect(left+dx,y+dy,w,h)
                    if not _native_form_rails(rgb,visible,rect,outlined=True):continue
                    candidate=rect.translated(roi.topLeft())
                    if _known_form_present(image,candidate,exclude,allow_hidden_labels=True,outlined=True):
                        return candidate

    # For a stack over the fields, the exposed ends of all three pink
    # strips may be narrower than an ordinary label. Require the caption,
    # connected frame, and noncontradictory controls as independent proof.
    aligned=pink[:-2*pitch]&pink[pitch:-pitch]&pink[2*pitch:]
    bands=_runs(np.flatnonzero(aligned.sum(1)>=max(6,round(8*scale))),gap=round(8*scale))
    budget=8
    for top,end in bands[:8]:
        if not 7*scale<=end-top+1<=20*scale:continue
        runs=_runs(np.flatnonzero(aligned[top:end+1].sum(0)>=(end-top+1)*.22),gap=round(3*scale))
        for start,stop in runs[:8]:
            if not 12*scale<=stop-start+1<=114*scale:continue
            if budget<=0:return None
            budget-=1
            x=start-round(6*scale);y=top-round(28*scale)
            for dx,dy in ((0,0),(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,-1),(-1,1),(1,1)):
                rect=QRect(x+dx,y+dy,w,h).translated(roi.topLeft())
                if not roi.contains(rect):continue
                if (_exposed_form_structure(image,rect,exclude)
                        and _known_form_present(image,rect,exclude,require_caption_ink=True)):
                    return rect
    return None


def _outlined_inputs(rgb,visible,rect):
    """A footer or three plain white blocks cannot replace hidden labels."""
    scale=rect.width()/232
    x=rect.x()+round(222*scale)
    width=max(8,round(12*scale))
    for i in range(3):
        y=rect.y()+round((27+20*i)*scale)
        lines=slice(y-1,y+max(2,round(2*scale)))
        region=lines,slice(x-width,x)
        if not ((visible[region]&(rgb[region].max(2)<80)).sum(1)>=width*.8).any():return False
    return True


def _field_corners(rgb,visible,scale):
    """Check the exposed ends of all three boxes under wide price labels.

    The caller separately verifies both footer buttons and both rails.
    Each corner needs a black cap, light interior and a vertical boundary
    against the form paper. Every sampled pixel must be outside our labels.
    """
    x=round(224*scale)
    depth=max(3,round(4*scale))
    for i in range(3):
        y=round((27+20*i)*scale)
        strip=slice(x-depth-1,x-1)
        for pos in (y,round((43+20*i)*scale)):
            band=slice(pos-1,pos+max(2,round(2*scale)))
            ink=(rgb[band,strip].max(2)<75)&visible[band,strip]
            if not ink.all(1).any():return False
        middle=slice(y+round(3*scale),y+round(13*scale))
        if not visible[middle,strip].all() or not _field_paper(rgb[middle,strip],i).all():return False
        outer=x+round(2*scale)
        if not (visible[middle,x]&visible[middle,outer]
                &(rgb[middle,x].max(1)<75)&(rgb[middle,outer].min(1)>195)).all():return False
    return True


def _native_form_rails(rgb,visible,rect,*,outlined=False):
    """Expose both measured dark/white/dark rails; owned paint is never proof."""
    s=rect.width()/232
    if (not QRect(0,0,rgb.shape[1],rgb.shape[0]).contains(rect)
            or not .65<=s<=2.1):return False
    minimum=max(12,round(20*s))
    # The bottom has an extra bevel pixel between its inner dark stroke and
    # white rail. Bound that stroke to two adjacent lanes, rather than requiring
    # it at the right edge's exact three-pixel spacing.
    offsets=[int(offset*s) for offset in (3.5,2.5,1.5,.5)]
    if s<1:offsets=[3,2,1,0]
    right=[rect.right()-offset for offset in offsets]
    bottom=[rect.bottom()-offset for offset in offsets]
    ys=np.arange(rect.top()+round(18*s),rect.bottom()-round(6*s))
    xs=np.arange(rect.left()+round(6*s),rect.right()-round(6*s))
    for vertical,colors,shown in ((True,rgb[ys[:,None],right],visible[ys[:,None],right]),
                                  (False,rgb[bottom,xs[:,None]],visible[bottom,xs[:,None]])):
        known=shown.all(axis=1)
        if int(known.sum())<minimum:return False
        middle=colors[:,2,:];a=np.minimum(colors[:,0,:].max(1),colors[:,1,:].max(1));b=colors[:,3,:]
        white=(middle.min(1)>=205)&(middle.max(1)-middle.min(1)<=50)
        contrast=(middle.max(1)-b.max(1)>=35)
        # Downsampling the three native strokes below 1x can omit the inner
        # dark pixel. The outer white/dark edge must still survive on both rails.
        if s>=1:contrast&=middle.max(1)-a>=35
        if int((white&contrast&known).sum())>=int(known.sum())*.7:continue
        if not outlined or s>=1:return False
        # At 75% nearest-neighbour sampling can drop the white stroke.
        # Require the specific remaining paper/double rail and footer bevel.
        high=colors.max(2);low=colors.min(2)
        if vertical:
            pair=(low[:,1]>=205)&(high[:,2]<170)&(high[:,3]<170)
        else:
            pair=(high[:,1]<170)&(low[:,2]>=180)&(high[:,3]<170)
        if (pair&known).sum()<known.sum()*.7:return False
    return True


def _known_form_present(image,rect,exclude,*,allow_hidden_labels=False,complete_controls=False,require_caption_ink=False,outlined=False,partial=False):
    """Recheck a measured form when a cursor fragments one label's colour run."""
    if image is None or image.isNull() or not image.rect().contains(rect):return False
    s=rect.width()/232
    if not .65<=s<=2.1:return False
    patch=image.copy(rect).convertToFormat(QImage.Format.Format_RGBA8888)
    rows=np.frombuffer(patch.constBits(),dtype=np.uint8).reshape(patch.height(),patch.bytesPerLine())
    rgb=rows[:,:patch.width()*4].reshape(patch.height(),patch.width(),4)[:,:,:3].astype(np.int16)
    visible=np.ones(rgb.shape[:2],dtype=bool)
    for hidden in exclude:
        part=rect.intersected(hidden.adjusted(-1,-1,1,1))
        if not part.isEmpty():visible[part.y()-rect.y():part.bottom()-rect.y()+1,part.x()-rect.x():part.right()-rect.x()+1]=False
    def check(x,y,w,h,predicate,fraction,control=False):
        yy=slice(round(y*s),round((y+h)*s));xx=slice(round(x*s),round((x+w)*s))
        exposed=visible[yy,xx];colors=rgb[yy,xx];count=int(exposed.sum())
        if control and count<max(12,round(20*s*s),exposed.size*(.08 if outlined else .2)):return None
        return count>=max(12,round(20*s*s)) and int((predicate(colors)&exposed).sum())>=count*fraction
    pink=lambda a:(a[:,:,0]>=150)&(a[:,:,0]-a[:,:,1]>=35)&(a[:,:,2]-a[:,:,1]>=15)&(a[:,:,2]<=220)
    white=lambda a:(a.min(axis=2)>=220)&(a.max(axis=2)-a.min(axis=2)<45)
    orange=lambda a:(a[:,:,0]>=190)&(a[:,:,0]-a[:,:,1]>=25)&(a[:,:,1]-a[:,:,2]>=12)
    caption=check(5,4,220,13,white,.6)
    if require_caption_ink and (not check(6,5,79,13,white,.55)
            or not check(6,5,79,13,lambda rgb:rgb.max(2)<150,.025)):return False
    inputs=[check(118,29+20*i,104,12,lambda a:_field_paper(a,i),.75,control=True) for i in range(3)]
    buttons=[check(x,118,40,12,orange,.35,control=True) for x in (132,182)]
    labels=[check(6,27+20*i,108,16,pink,.25,control=allow_hidden_labels) for i in range(3)]
    if partial:
        # Only a short interruption at an already verified location. Covered
        # controls may be unknown. Missing or conflicting pixels never count.
        return (not visible.all() and not any(v is False for v in (*labels,*inputs,*buttons))
                and any(labels) and sum(v is True for v in inputs)>=2 and any(buttons)
                and _native_form_rails(rgb,visible,QRect(0,0,rect.width(),rect.height())))
    if complete_controls:
        return bool(caption and all(value is True for value in (*labels,*inputs,*buttons)))
    if caption and all(value is True for value in labels):
        if _form_controls(image,rect,exclude,inputs,buttons):return True
        if not allow_hidden_labels:return False
    if not allow_hidden_labels or any(value is False for value in labels):return False
    bounds=QRect(0,0,rect.width(),rect.height())
    if (None in inputs and not any(v is False for v in inputs) and all(buttons)
            and _field_corners(rgb,visible,s)
            and _native_form_rails(rgb,visible,bounds,outlined=True)):
        return True
    if outlined and not _outlined_inputs(rgb,visible,bounds):return False
    if not outlined and not any(value is False for value in inputs) and None in inputs:
        # The remaining strip of a known field may be under 20% wide. Recheck
        # its outlines locally before paying for another whole-shop search.
        if _outlined_inputs(rgb,visible,bounds):
            outlined=True
            inputs=[check(118,29+20*i,104,12,lambda a:_field_paper(a,i),.75,control=True) for i in range(3)]
    # Relocation of an already verified form may hide every magenta label.
    # Three exposed input fields, an exposed footer button and both exact
    # native rails provide independent current geometry. Contradictory visible
    # controls still veto it; no entirely covered surface can establish a form.
    return (all(value is True for value in inputs) and any(value is True for value in buttons)
            and not any(value is False for value in buttons)
            and _native_form_rails(rgb,visible,bounds,outlined=outlined))


def _intact_form_at(image,rect):
    """Capture may omit our labels despite their reported rectangles.

    Only a complete native colour grid and both physical rails can override
    those exclusion rectangles. An opaque/partially painted label cannot supply
    the three magenta labels, three white fields and two orange controls.
    """
    if not _known_form_present(image,rect,(),complete_controls=True):return False
    patch=image.copy(rect).convertToFormat(QImage.Format.Format_RGBA8888)
    data=np.frombuffer(patch.constBits(),np.uint8).reshape(patch.height(),patch.bytesPerLine())
    rgb=data[:,:patch.width()*4].reshape(patch.height(),patch.width(),4)[:,:,:3].astype(np.int16)
    return _native_form_rails(rgb,np.ones(rgb.shape[:2],dtype=bool),QRect(0,0,rect.width(),rect.height()))


def _intact_form(image,shop,exclude=()):
    rect=price_entry_dialog(image,shop,search_labels=exclude)
    if rect is None:return None
    area=rect.adjusted(-3,-3,3,3).intersected(image.rect())
    patch=image.copy(area).convertToFormat(QImage.Format.Format_RGBA8888)
    data=np.frombuffer(patch.constBits(),np.uint8).reshape(patch.height(),patch.bytesPerLine())
    rgb=data[:,:patch.width()*4].reshape(patch.height(),patch.width(),4)[:,:,:3].astype(np.int16)
    visible=np.ones(rgb.shape[:2],dtype=bool)
    # Pink-label endpoints can be one raster pixel inside the physical frame.
    offsets=sorted(((x,y) for x in range(-3,4) for y in range(-3,4)),key=lambda p:abs(p[0])+abs(p[1]))
    for x,y in offsets:
        candidate=rect.translated(x,y)
        if (image.rect().contains(candidate)
                and _native_form_rails(rgb,visible,candidate.translated(-area.x(),-area.y()))
                and _known_form_present(image,candidate,(),complete_controls=True)):return candidate
    return None


def _form_from_footer(image,shop,exclude,reference,*,raster=None):
    """Locate the form from physical rails when label fragments cannot place it."""
    if raster is not None:roi,rgb,visible,pink=raster
    else:
        roi=_search_area(image,shop,exclude)
        if roi is None:return None
        patch=image.copy(roi).convertToFormat(QImage.Format.Format_RGBA8888)
        data=np.frombuffer(patch.constBits(),np.uint8).reshape(patch.height(),patch.bytesPerLine())
        rgb=data[:,:patch.width()*4].reshape(patch.height(),patch.width(),4)[:,:,:3].astype(np.int16)
        visible=np.ones(rgb.shape[:2],dtype=bool)
        for hidden in exclude:
            part=roi.intersected(hidden.adjusted(-1,-1,1,1))
            if not part.isEmpty():visible[part.top()-roi.top():part.bottom()-roi.top()+1,
                part.left()-roi.left():part.right()-roi.left()+1]=False
    r,g,b=rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
    cold=reference is None
    label_tops=[]
    if cold:
        scale=max(.65,min(2.1,shop.width()/199))
        reference=QRect(0,0,round(232*scale),round(139*scale))
        starts=[top for top,bottom in _runs(np.flatnonzero(pink.sum(1)>=max(9,round(10*scale))),gap=max(1,round(scale)))
                if 6*scale<=bottom-top+1<=20*scale]
        # Two aligned bands are enough to narrow the footer search. A cursor
        # can split or shorten the third band. All three still need positive
        # label pixels, as well as the other form controls, at confirmation.
        label_tops={top-20*first*scale for top,next_top in combinations(starts[:24],2)
                    for first,last in ((0,1),(0,2),(1,2))
                    if abs(next_top-top-20*(last-first)*scale)<=2*scale}
        if not label_tops:return None
    orange=(r>=190)&(r-g>=25)&(g-b>=12)&visible
    s=reference.width()/232;seen=set();reach=max(3,round(4*s))
    for left,top,right,bottom in _colour_components(orange):
        height=bottom-top+1
        if not 6*s<=height<=20*s or not 8*s<=right-left+1<=55*s:continue
        if cold and not any(abs(top-first-91*s)<=5*s for first in label_tops):continue
        for end in (172,222):
            x=roi.x()+right+1-round(end*s);y=roi.y()+top-round(119*s)
            for dy in range(-reach,reach+1):
                for dx in range(-reach,reach+1):
                    rect=QRect(x+dx,y+dy,reference.width(),reference.height())
                    key=rect.getRect()
                    if key in seen or not roi.contains(rect):continue
                    seen.add(key)
                    local=rect.translated(-roi.x(),-roi.y())
                    if (_native_form_rails(rgb,visible,local)
                            and _known_form_present(image,rect,exclude,allow_hidden_labels=not cold,
                                                    complete_controls=cold,require_caption_ink=cold)):
                        return rect
    return None


@dataclass
class ShopPriceEntry:
    rectangle: QRect | None = None
    closed_at: float | None = None
    _memo_key: tuple | None = field(default=None,init=False,repr=False)
    _memo_rect: QRect | None = field(default=None,init=False,repr=False)
    _last_form: QRect | None = field(default=None,init=False,repr=False)
    _confirmed_at: float | None = field(default=None,init=False,repr=False)

    @property
    def blocking(self):return self.rectangle is not None or self.closed_at is not None

    def clear(self):
        self.rectangle=self.closed_at=self._memo_key=self._memo_rect=None
        self._last_form=self._confirmed_at=None

    def peek(self,image,shop,exclude=(),*,pointer=None,now=None):
        """Share one immutable frame's geometry with capture before UI delivery."""
        if image is None or image.isNull() or not isinstance(shop,QRect) or shop.isEmpty():return None
        cursor=cursor_rectangle(pointer,shop.width()/199)
        known_exclude=(*exclude,*((cursor,) if cursor is not None else ()))
        key=(image.cacheKey(),shop.getRect(),tuple(rect.getRect() for rect in known_exclude))
        if key!=self._memo_key:
            previous=self.rectangle
            self._memo_rect=(QRect(previous) if previous is not None
                and (_known_form_present(image,previous,known_exclude,allow_hidden_labels=True)
                     or _intact_form_at(image,previous))
                else price_entry_dialog(image,shop,exclude,recover_fragments=self._last_form is None))
            if self._memo_rect is None and exclude:self._memo_rect=_intact_form(image,shop,exclude)
            if self._memo_rect is None and self._last_form is not None:
                self._memo_rect=_form_from_footer(image,shop,exclude,self._last_form)
            self._memo_key=key
        if self._memo_rect is not None:return QRect(self._memo_rect)
        if (self.rectangle is not None and self._confirmed_at is not None and known_exclude
                and 0<=(time.monotonic() if now is None else now)-self._confirmed_at<=.20
                and _known_form_present(image,self.rectangle,known_exclude,allow_hidden_labels=True,partial=True)):
            return QRect(self.rectangle)
        return None

    def observe(self,image,shop,exclude=(),*,now=None,pointer=None):
        before=self.blocking;previous=self.rectangle
        if now is None:now=time.monotonic()
        self.rectangle=self.peek(image,shop,exclude,pointer=pointer,now=now)
        if self.rectangle is not None:
            self.closed_at=None
            self._last_form=QRect(self.rectangle)
            if self._memo_rect is not None:self._confirmed_at=now
        elif previous is not None:
            self.closed_at=now
            self._confirmed_at=None
        return before!=self.blocking or previous!=self.rectangle

    def accept(self,started_at,*,verified=False,closed=False):
        if self.rectangle is not None or self.closed_at is None:return False
        if started_at is None or started_at<self.closed_at or not (verified or closed):return False
        self.closed_at=None;self._last_form=None
        return True
