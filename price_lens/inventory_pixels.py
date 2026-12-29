"""Native inventory decoration, separated from item and control identity."""
from dataclasses import dataclass
from math import ceil,floor

import numpy as np
from PySide6.QtCore import QRect
from PySide6.QtGui import QImage

CELL_BEVEL=((206,201,190),(225,223,213),(245,246,247))
BEVEL_SEGMENTS=tuple((CELL_BEVEL[i],CELL_BEVEL[j]) for i,j in ((0,1),(1,2),(0,2)))
TAB_PAPER_BLENDS=((2,2,2),(4,4,3),(6,5,5),(8,7,6),(10,9,8))


def tab_bounds(width,height,tab):
    if type(tab) is not int or not 0<=tab<6 or not 130<=width<=435:return None
    scale=width/207
    # One physical antialias fringe follows the sprite at fractional scaling.
    rect=QRect(floor((6+33*tab)*scale)-1,floor(22*scale)-1,
               ceil((35+33*tab)*scale)-floor((6+33*tab)*scale)+2,
               ceil(41*scale)-floor(22*scale)+2)
    return rect if QRect(0,0,width,height).contains(rect) else None


def _white_pulse(old,new,active,fringe):
    if np.array_equal(old,new):return True
    a,b=255-old.astype(np.int32),255-new.astype(np.int32)
    ma,mb=a.max(2),b.max(2)
    lo,hi=np.minimum(ma,mb),np.maximum(ma,mb)
    limit=np.where(lo<=30,14,8)
    # Bright antialiased tab edges can round down by half a channel
    # level. At peak white a 29-level edge becomes 2, not 2.32.
    rounding=np.where(lo<=30,limit//2,0)
    if np.any(np.where(lo==0,hi>2,hi>limit*lo+rounding)):return False
    edge=fringe+1
    changed=np.any(np.abs(a*mb[:,:,None]-b*ma[:,:,None])>3*(ma+mb)[:,:,None],axis=2)
    if changed.any():
        bright=(old.min(2)>=218)|(new.min(2)>=218)
        inner=changed[edge:-edge,edge:-edge]
        if inner.any() or np.any(changed&~bright):return False
        ar,br=a[changed],b[changed]
        fitted=np.zeros(len(ar),dtype=bool)
        # At the sprite edge the raster mixes white with the stationary
        # header paper (245, 246, 247). Fit only those native endpoints.
        for offset in TAB_PAPER_BLENDS:
            aa,bb=ar-offset,br-offset
            am,bm=np.abs(aa).max(1),np.abs(bb).max(1)
            fitted|=np.all(np.abs(aa*bm[:,None]-bb*am[:,None])<=3*(am+bm)[:,None],axis=1)
        if not fitted.all():return False
    height=a.shape[0]
    rows=np.flatnonzero(np.any((lo>0)&(hi>6*lo),axis=1)) if active else np.arange(height)
    if not len(rows):return True
    a,b=a[rows,fringe:-fringe],b[rows,fringe:-fringe]
    # Gray tab ink and peak flashes need a shared gain across each row.
    def coherent(first,second):
        sa,sb=first.sum(axis=(1,2))[:,None,None],second.sum(axis=(1,2))[:,None,None]
        gain=np.abs(first*sb-second*sa)<=3*(sa+sb)
        return (sa[:,0,0]>=0)&(sb[:,0,0]>=0)&gain.all(axis=(1,2))
    failed=~coherent(a,b)
    if np.any(failed&(rows>=edge)&(rows<height-edge)):return False
    # A resampled outer row may include the same stationary paper in both
    # captures. It still needs coherent ink after a single shared offset.
    for offset in TAB_PAPER_BLENDS:
        if not failed.any():break
        failed[failed]=~coherent(a[failed]-offset,b[failed]-offset)
    return not failed.any()


def same_header(before,after,tab):
    """Permit native white flashes while preserving the selected tab and UI ink."""
    if before.shape!=after.shape or before.ndim!=3 or before.shape[2]!=3:return False
    height,width,_=before.shape
    if tab_bounds(width,height,tab) is None:return False
    scale=width/207;corner=max(2,min(6,ceil(2*scale)+1))
    strict=np.ones((height,width),dtype=bool)
    strict[:corner,:corner]=False;strict[:corner,-corner:]=False
    minimum=max(24,floor(64*scale*scale+.5))
    def selected(rgb):
        r,g,b=rgb.astype(np.int16).transpose(2,0,1)
        red,blue=r-g,b-g
        pink=(r>=180)&(g>=45)&(b>=60)&(blue>=4)&(blue<55)
        faded=(r>=242)&(g>=225)&(blue>=2)&(blue<4)&(3*blue<=red+2)&(red<=7*blue+3)
        return int(((red>=8)&(pink|faded)).sum())>=minimum
    for index in range(6):
        rect=tab_bounds(width,height,index)
        if rect is None:return False
        region=np.s_[rect.top():rect.bottom()+1,rect.left():rect.right()+1]
        strict[region]=False
        old,new=before[region],after[region];active=index==tab
        if selected(old)!=active or selected(new)!=active:return False
        if not _white_pulse(old,new,active,ceil(scale)+1):return False
    return np.array_equal(before[strict],after[strict])


def rgb_pixels(image,rect):
    patch=image.copy(rect).convertToFormat(QImage.Format.Format_RGBA8888)
    data=np.frombuffer(patch.constBits(),np.uint8).reshape(rect.height(),patch.bytesPerLine())
    return data[:,:rect.width()*4].reshape(rect.height(),rect.width(),4)[:,:,:3].copy()


@dataclass(frozen=True)
class InventoryHeader:
    rect: tuple
    tab: int
    pixels: bytes

    @classmethod
    def capture(cls,image,source,tab):
        rect=QRect(source.x(),source.y(),source.width(),floor(45*source.width()/207+.5))
        if not image.rect().contains(rect):return None
        pixels=rgb_pixels(image,rect)
        if not same_header(pixels,pixels,tab):return None
        return cls(rect.getRect(),tab,pixels.tobytes())

    def matches(self,image):
        rect=QRect(*self.rect)
        if not image.rect().contains(rect):return False
        old=np.frombuffer(self.pixels,np.uint8).reshape(rect.height(),rect.width(),3)
        current=rgb_pixels(image,rect)
        return np.array_equal(old,current) or same_header(old,current,self.tab)


def _same_bevel_tint(old,new,edge):
    """Fit both captures to the same native bevel, including resampled shades."""
    def fit(channels,low,high):
        r,g,b=channels
        r0,g0,b0=low
        dr,dg,db=(end-start for start,end in zip(low,high))
        denominator=(255-r0)*db+dr*b0
        # Solve red and blue for the part of the pixel still showing the base
        # bevel and how far that base sits between its two native shades.
        bevel=np.clip((255-r)*db+dr*b,0,denominator)
        shade=np.clip((r-255)*b0+(255-r0)*b,0,bevel)
        gold=denominator-bevel
        tolerance=4*denominator
        green=g0*bevel+dg*shade
        fits=((np.abs(r*denominator-(r0*bevel+dr*shade+255*gold))<=tolerance)
              &(np.abs(b*denominator-(b0*bevel+db*shade))<=tolerance)
              &(g*denominator>=green+136*gold-tolerance)
              &(g*denominator<=green+221*gold+tolerance))
        return bevel,shade,fits

    before=old[edge,:3].T.astype(np.int64)
    after=new[edge,:3].T.astype(np.int64)
    matched=np.zeros(before.shape[1],dtype=bool)
    for low,high in BEVEL_SEGMENTS:
        a,shade_a,fit_a=fit(before,low,high)
        b,shade_b,fit_b=fit(after,low,high)
        # Both frames need the same untinted shade to raster precision.
        matched|=fit_a&fit_b&(12*np.abs(shade_a*b-shade_b*a)<=a*b)
    result=np.zeros(edge.shape,dtype=bool)
    result[edge]=matched
    return result


def same_cell(before,after,width,height,visible,scale):
    """Keep icon pixels exact while recognizing the native rim and its fringe.

    The top of a newly highlighted cell has a gold scanline one pixel inside
    its blended edge. Require that scanline to align with gold or the native
    bare bevel in the other image before accepting adjoining colour changes.
    """
    old=np.frombuffer(before,np.uint8).reshape(height,width,4)
    new=np.frombuffer(after,np.uint8).reshape(height,width,4)
    exposed=np.zeros((height,width),dtype=bool)
    for rect in visible:exposed[rect.top():rect.bottom()+1,rect.left():rect.right()+1]=True
    core_minimum=max(16,floor(16*scale*scale+.5))
    depth=min(ceil(2*scale),width//4,height//4)
    exposed_interior=depth and int(exposed[depth:-depth,depth:-depth].sum())>=core_minimum
    if exposed_interior and before==after:return True
    changed=np.any(old!=new,axis=2)&exposed
    if exposed_interior and not changed.any():return True
    def gold(rgb):
        rgb=rgb[:,:,:3].astype(np.int32);r,g,b=rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
        return (r>=225)&(g>=100)&(r>=g)&(b<=80)&(g-b>=70)
    rim=max(1,ceil(scale));core=exposed.copy()
    core[:rim]=False;core[-rim:]=False;core[:,:rim]=False;core[:,-rim:]=False
    old_gold,new_gold=gold(old),gold(new)
    paired_gold=old_gold&new_gold
    allowed=paired_gold&~core
    # A native highlight can blend towards the pale cell edge or over the tip
    # of the icon. These colours alone are not evidence: each column/row must
    # also have its own exposed, aligned gold anchor in both captured frames.
    def fringe(rgb):
        rgb=rgb[:,:,:3].astype(np.int32);r,g,b=rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
        pale=(rgb.min(2)>=220)&(rgb.max(2)-rgb.min(2)<=35)&(r+4>=g)&(g+4>=b)
        return ((r>=24)&(g>=24)&(r+4>=g)&(g>=b+8))|pale
    old_fringe,new_fringe=fringe(old),fringe(new)
    def bare_cell(rgb):
        rgb=rgb[:,:,:3].astype(np.int16)
        # A scaled plain bevel can blend the adjacent native colours. Fit
        # the same blend in every channel, with a small raster tolerance.
        plain=np.zeros(rgb.shape[:2],dtype=bool)
        for low,high in BEVEL_SEGMENTS:
            base=np.asarray(low,dtype=np.int16);direction=np.asarray(high,dtype=np.int16)-base
            span=int(direction[0])
            delta=rgb-base;mix=np.clip(delta[:,:,0],0,span)
            plain|=np.all(np.abs(delta*span-mix[:,:,None]*direction)<=4*span,axis=2)
        return plain
    old_bare,new_bare=bare_cell(old),bare_cell(new)
    raster_depth=depth+int(abs(scale-1)>.02)
    bevel_edge=exposed.copy()
    bevel_edge[raster_depth:-raster_depth,raster_depth:-raster_depth]=False
    tint_pair=_same_bevel_tint(old,new,bevel_edge)
    # Require a visible, aligned native edge. Unchanged bare bevel alone
    # cannot attest to a flash.
    tint_anchor=tint_pair&~(old_bare&new_bare)&((old[:,:,2]<160)|(new[:,:,2]<160))
    # A dim outline may have no fully gold pixels. Require a measurable shift
    # along the same bevel-to-gold ramp in one direction across the exposed
    # edge. Neither a lone tinted pixel nor opposing changes prove a pulse.
    blue_delta=new[:,:,2].astype(np.int16)-old[:,:,2]
    lighter=tint_pair&(blue_delta>0)
    stronger=tint_pair&(blue_delta<0)
    decorations=((paired_gold,old_fringe&new_fringe,None),
                 (old_bare&new_gold,old_bare&(new_gold|new_fringe),old_bare&new_fringe&~new_gold),
                 (new_bare&old_gold,new_bare&(old_gold|old_fringe),new_bare&old_fringe&~old_gold),
                 (tint_anchor,tint_pair,None),
                 (lighter&(blue_delta>=5),lighter,lighter),
                 (stronger&(blue_delta<=-5),stronger,stronger))
    if width==height==32 and scale==1:
        # Stack digits can touch the very left edge. Only accept their
        # black outline disappearing under a continuous native gold line
        # when the rest of that line is proved against the bare cell.
        for plain,lit,bare in ((old,new_gold,old_bare),(new,old_gold,new_bare)):
            showing=exposed[:,0]
            matched=showing&bare[:,0]&lit[:,0]
            if matched.sum()<max(8,.8*showing.sum()):continue
            digit=showing&lit[:,0]&(plain[:,0,:3]==0).all(1)
            digit[:height//2]=False
            if 0<digit.sum()<=4 and (matched|digit).sum()==showing.sum():
                allowed[:,0]|=digit
    if .74<=scale<=.76:
        # At 75%, the entire top bevel may contribute only one quarter
        # of a pixel over the light paper. Undo that shared blend before
        # checking the native gold ramp. Never extend it into the icon.
        paper=np.array(CELL_BEVEL[-1],dtype=np.int16)
        def unblend(row):
            return (row[:,:3].astype(np.int16)*4-3*paper)
        a,b=unblend(old[0]),unblend(new[0])
        def bevel(values):
            red,green,blue=values.T
            # Quantization of the blended sample contributes up to two
            # levels on top of the ordinary four-level raster tolerance.
            mix=1-blue/190
            return ((blue>=-4)&(blue<=194)&(np.abs(red-(206+49*mix))<=6)
                    &(green>=201-65*mix-6)&(green<=201+20*mix+6))
        anchors=bevel(a)&bevel(b)&exposed[0]
        for sign in (-1,1):
            line=anchors&(sign*blue_delta[0]>=2)
            if line.sum()>=max(8,.8*exposed[0].sum()):
                allowed[0]|=line
    minimum=max(8,ceil(8*scale))
    for axis in (0,1):
        for reverse in (False,True):
            for offset in range(depth):
                position=(height if axis==0 else width)-1-offset if reverse else offset
                shown=exposed[position,:] if axis==0 else exposed[:,position]
                band=(slice(height-1-offset,height) if reverse else slice(0,offset+1)) if axis==0 else (
                      slice(width-1-offset,width) if reverse else slice(0,offset+1))
                for evidence,tones,soft in decorations:
                    anchors=(evidence[position,:] if axis==0 else evidence[:,position])&shown
                    count=int(anchors.sum())
                    if count<minimum or count*5<int(shown.sum())*4:continue
                    scaled_phase=soft is not None and abs(scale-1)>.02
                    if scaled_phase:
                        end_pixels=soft[position,:] if axis==0 else soft[:,position]
                        # The end of a scaled line can blend into the adjacent
                        # background. Only the two outer cell pixels may use
                        # the neighbouring gold anchor for that weaker tint.
                        anchors[0]|=anchors[1]&shown[0]&end_pixels[0]
                        anchors[-1]|=anchors[-2]&shown[-1]&end_pixels[-1]
                    if axis==0:
                        qualified=anchors[None,:]&tones[band,:]
                        allowed[band,:]|=qualified;core[band,:]&=~qualified
                    else:
                        qualified=anchors[:,None]&tones[:,band]
                        allowed[:,band]|=qualified;core[:,band]&=~qualified
                    if scaled_phase:
                        # Raster scaling blends the last gold scanline onto
                        # one adjacent physical pixel. The fringe needs its
                        # own plain counterpart and this same line's anchors.
                        inside=position+(-1 if reverse else 1)
                        edge=(inside,slice(None)) if axis==0 else (slice(None),inside)
                        qualified=anchors&soft[edge]
                        allowed[edge]|=qualified;core[edge]&=~qualified
    if int(core.sum())<core_minimum:return False
    return not np.any(changed&~(allowed&(old[:,:,3]==new[:,:,3])))
