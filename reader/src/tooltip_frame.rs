//! Native description frames measured from raw captured pixels.
//! A repeated interior stroke is not a boundary: a positive frame needs the
//! horizontal cap to terminate at both corners. No text/market identity is used.
use crate::tooltip_surface::{Dot, rgb, title_light};
use minerva_core::{Frame, ScreenPoint};
use serde_json::{Value, json};

pub(crate) const STANDARD_PANEL_SPAN: f32 = 740.0;
pub(crate) const INVENTORY_PANEL_SPAN: f32 = 960.0;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct BoxRect {
    pub x: u32,
    pub y: u32,
    pub w: u32,
    pub h: u32,
}
impl BoxRect {
    pub(crate) fn right(self) -> u32 { self.x + self.w }
    pub(crate) fn bottom(self) -> u32 { self.y + self.h }
    pub(crate) fn contains(self, x: i32, y: i32) -> bool {
        x >= self.x as i32 && y >= self.y as i32
            && x < self.right() as i32 && y < self.bottom() as i32
    }
    pub(crate) fn encloses(self, other: Self) -> bool {
        other.x >= self.x && other.y >= self.y && other.right() <= self.right()
            && other.bottom() <= self.bottom()
    }
    pub(crate) fn global(self, origin: minerva_core::ScreenPoint) -> Value {
        json!({"x":i64::from(self.x)+i64::from(origin.x),"y":i64::from(self.y)+i64::from(origin.y),"width":self.w,"height":self.h})
    }
}

#[derive(Clone, Copy)]
pub(crate) struct Panel {
    pub rect: BoxRect,
    pub title: BoxRect,
    pub cap: bool,
    pub marker: bool,
    pub right_trim: u32,
}

fn outer_stroke(s: f32) -> u32 {
    (2.0 * s).round().max(2.0) as u32
}

pub(crate) fn clipped_right_width(s: f32) -> u32 {
    ((3.0 * s).ceil() as u32).max(outer_stroke(s) + 1)
}

pub(crate) fn edge(frame: &Frame, x: u32, y: u32, s: f32, horizontal: bool) -> bool {
    let outer = outer_stroke(s);
    // Both outer strokes remain dark, with a real reversal at the middle.
    // Native translucent rims also blend with white inventory behind them at
    // 1x; the old near-equal endpoint rule lost their actual outer boundary.
    let tolerance = if (s - 1.0).abs() < 0.1 { 65 } else { 80 };
    for phase in 0..s.ceil().max(1.0) as u32 {
        let point = |d| if horizontal {(x,y+phase+d)} else {(x+phase+d,y)};
        let (ex,ey)=point(outer);
        if ex>=frame.width || ey>=frame.height {continue}
        let (ax,ay)=point(0);let a=rgb(frame,ax,ay);let c=rgb(frame,ex,ey);
        if !(0..3).all(|i|a[i]<180&&c[i]<180&&a[i].abs_diff(c[i])<=tolerance) {continue}
        for middle in [s.floor().max(1.0) as u32,s.ceil().max(1.0) as u32] {
            let (bx,by)=point(middle);let b=rgb(frame,bx,by);
            if (0..3).any(|i| {
                let d=i16::from(b[i])-i16::from(a[i]);
                let e=i16::from(b[i])-i16::from(c[i]);
                d>=18&&e>=18 || d<=-18&&e<=-18
            }) {return true}
        }
    }
    false
}

fn masked(x: u32, y: u32, w: u32, h: u32, exclude: &[BoxRect]) -> bool {
    exclude.iter().any(|r| x.saturating_add(w)>r.x.saturating_sub(1)
        && x<r.right().saturating_add(1) && y.saturating_add(h)>r.y.saturating_sub(1)
        && y<r.bottom().saturating_add(1))
}

fn known_edge(frame: &Frame,x: u32,y: u32,s: f32,horizontal: bool,exclude: &[BoxRect]) -> Option<bool> {
    // Match Python's one-pixel mask margin and seven-pixel sample envelope.
    // Our own paint is unknown; it cannot supply or contradict a native rim.
    let (w,h)=if horizontal {(1,7)} else {(7,1)};
    if masked(x,y,w,h,exclude) {None} else {Some(edge(frame,x,y,s,horizontal))}
}

pub(crate) fn right_edge(frame: &Frame, x: u32, y: u32, s: f32, exclude: &[BoxRect]) -> Option<bool> {
    if x + outer_stroke(s) < frame.width {
        return known_edge(frame, x, y, s, false, exclude);
    }
    // A window crop can omit the outer dark stroke. Require the actual dark
    // interior and brighter middle stroke on the remaining pixels. A body
    // extending to the boundary with its whole right rail lost stays unknown.
    let visible = frame.width.saturating_sub(x);
    let missing = outer_stroke(s) + 1 - visible;
    if x == 0 || missing > s.ceil() as u32 || visible <= s.floor().max(1.0) as u32 {
        return Some(false);
    }
    if masked(x - 1, y, visible + 1, 1, exclude) {
        return None;
    }
    let inside = rgb(frame, x - 1, y);
    let inner = rgb(frame, x, y);
    let tolerance = if (s - 1.0).abs() < 0.1 { 65 } else { 80 };
    if !(0..3).all(|i| inside[i] < 180 && inner[i] < 180 && inside[i].abs_diff(inner[i]) <= tolerance) {
        return Some(false);
    }
    let middles = [s.floor().max(1.0) as u32, s.ceil().max(1.0) as u32];
    Some(middles.into_iter().filter(|&offset| offset < visible).any(|offset| {
        let line = rgb(frame, x + offset, y);
        (0..3)
            .filter(|&i| line[i].saturating_sub(inner[i].max(inside[i])) >= 18)
            .count() >= 2
    }))
}

fn closed_cap(frame: &Frame, left: u32, right: u32, top: u32, s: f32,exclude: &[BoxRect]) -> bool {
    // An inventory rail showing through the body cannot end the description's
    // cap. A real corner has a short break beyond it, including when another
    // description starts just a few pixels away.
    let step=s.round().max(1.0) as u32;
    let middle=(5.0*s).round() as u32;
    let offsets=[middle.saturating_sub(step),middle,middle+step];
    // Match Python's bounded two-of-three corner proof. A single changing
    // background pixel cannot erase an otherwise current translucent cap.
    if offsets.iter().filter(|&&d|known_edge(frame,left+d,top,s,true,exclude)==Some(true)).count()<2
        || offsets.iter().filter(|&&d|known_edge(frame,right.saturating_sub(d),top,s,true,exclude)==Some(true)).count()<2 {return false}
    let after=right+(3.0*s).ceil() as u32;
    let before=left.saturating_sub((4.0*s).ceil() as u32);
    if right+outer_stroke(s)>=frame.width {
        // Pixels beyond the crop cannot establish a termination. Both
        // corners still need their visible inner strokes and the left break.
        // Use the short seam immediately beside the left rail. A comparison
        // can start three pixels after the neighboring description.
        return left>=2*step && [left-step,left-2*step].into_iter()
            .all(|x|known_edge(frame,x,top,s,true,exclude)==Some(false))
    }
    let outside=[before,after,after+step];
    outside.iter().filter(|&&x|known_edge(frame,x,top,s,true,exclude)==Some(false)).count()>=2
}

pub(crate) fn panel_from_header(frame: &Frame, dot: Dot, s: f32, marker: bool) -> Option<Panel> {
    panel_with_exclusions(frame,dot,s,marker,&[],STANDARD_PANEL_SPAN)
}

pub(crate) fn panel_with_exclusions(frame: &Frame,dot: Dot,s: f32,marker: bool,exclude: &[BoxRect],span:f32) -> Option<Panel> {
    let from=dot.y1+(6.0*s).round() as u32;
    let end=(dot.y1+(100.0*s).round() as u32).min(frame.height);
    let ys=(from..end).step_by((6.0*s).round().max(3.0) as usize);
    let n=ys.clone().count();if n<8 {return None}
    let inventory=span==INVENTORY_PANEL_SPAN;
    let score=|x,check_right| {
        let sample=|y| if check_right {right_edge(frame,x,y,s,exclude)}
                       else {known_edge(frame,x,y,s,false,exclude)};
        let mut seen=0;let mut hits=0;
        for hit in ys.clone().filter_map(sample) {
            seen+=1;hits+=usize::from(hit);
        }
        if seen>=4 {return (hits*100/seen,false)}
        // Stacked shop labels may cover every ordinary sample below
        // the name. Only propose a capped inventory frame when the
        // exposed rail beside the title is independently intact.
        if inventory && !exclude.is_empty() && seen==hits {
            let start=dot.y0.saturating_sub((9.0*s).round() as u32);
            let near=(start..from).step_by((3.0*s).round().max(2.0) as usize);
            let mut exposed=0;
            let mut aligned=0;
            for hit in near.filter_map(sample) {
                exposed+=1;
                aligned+=usize::from(hit);
            }
            if aligned>=4 && aligned*100>=exposed*65 {return (aligned*100/exposed,true)}
        }
        (0,false)
    };
    let lo=dot.x0.saturating_sub((28.0*s).ceil() as u32);
    let hi=dot.x0.saturating_sub((4.0*s).floor() as u32);
    let mut lefts:Vec<_>=(lo..hi).filter(|&x|score(x,false).0>=65).collect();
    // A foreground frame may have less contrast than an inventory rail behind
    // it. Evaluate complete rectangles for all nearby left-edge hypotheses.
    let expected=dot.x0.saturating_sub((9.0*s).round() as u32);
    lefts.sort_by_key(|x|(x.abs_diff(expected),std::cmp::Reverse(score(*x,false).0)));
    let mut fallback=None;
    for left in lefts.into_iter().take(16) {
        // Bound plausible rails independently of scene complexity.
        let left_needs_cap=score(left,false).1;
        let last=if inventory {1} else {outer_stroke(s)};
        let rights=(left+(140.0*s).round() as u32
            ..(left+(span*s).round() as u32).min(frame.width.saturating_sub(last)))
            .filter_map(|x| {
                let (confidence,needs_cap)=score(x,true);
                (confidence>=65).then_some((x,needs_cap))
            });
        for (right,right_needs_cap) in rights.take(64) {
            if !left_needs_cap && !right_needs_cap && right+outer_stroke(s)<frame.width {
                fallback.get_or_insert((left,right));
            }
            let xs=(left+(5.0*s).round() as u32..right.saturating_sub((4.0*s).round() as u32))
                .step_by((6.0*s).round().max(3.0) as usize);
            let total=xs.clone().count();if total<10 {continue}
            // Owner tags can add header lines. Dark scenery can erase part of
            // a translucent cap; closed corners and both side rails still bind it.
            let caps=(dot.y0.saturating_sub((96.0*s).ceil() as u32)
                ..dot.y0.saturating_sub((5.0*s).floor() as u32))
                .filter(|&y| {
                    let known:Vec<_>=xs.clone().filter_map(|x|known_edge(frame,x,y,s,true,exclude)).collect();
                    known.len()>=10 && known.iter().filter(|&&hit|hit).count()*2>=known.len()
                        &&closed_cap(frame,left,right,y,s,exclude)
                });
            for top in caps.take(8) {
                if let Some(panel)=finish_panel(frame,dot,s,left,right,top,true,marker,exclude) {return Some(panel)}
            }
        }
    }
    // Incomplete framed bodies remain ambiguity evidence only. They never
    // authorize a standalone source or marker-free title read.
    let (left,right)=fallback?;
    finish_panel(frame,dot,s,left,right,dot.y0.saturating_sub((15.0*s).round() as u32),false,marker,exclude)
}

/// A map edge behind one side can continue past the real lower corners.
/// Only reconsider a failed masked rail when the panel has a second closed
/// cap, both sides leading into it and a visible break below at least one.
fn exposed_bottom(frame: &Frame, left: u32, right: u32, top: u32, bottom: u32,
                  s: f32, exclude: &[BoxRect]) -> Option<u32> {
    if exclude.is_empty() || ![left,right].into_iter().any(|x|
        masked(x,top,7,bottom-top,exclude)) {return None}
    let px=|v:f32|(v*s).round().max(1.0) as u32;
    let columns=(left+px(5.0)..right.saturating_sub(px(4.0))).step_by(px(6.0) as usize);
    for y in (top+px(80.0)..bottom.saturating_sub(px(8.0))).rev() {
        if !closed_cap(frame,left,right,y,s,exclude) {continue}
        let side=|x,yy| if x==right {right_edge(frame,x,yy,s,exclude)}
            else {known_edge(frame,x,yy,s,false,exclude)};
        if ![left,right].into_iter().all(|x|side(x,y-px(6.0))==Some(true))
            || ![left,right].into_iter().any(|x|
                [5.0,6.0,7.0].into_iter().all(|offset|side(x,y+px(offset))==Some(false))) {
            continue;
        }
        let mut hits=0;
        let mut seen=0;
        for hit in columns.clone().filter_map(|x|known_edge(frame,x,y,s,true,exclude)) {
            seen+=1;
            hits+=usize::from(hit);
        }
        if seen>=10 && hits*4>=seen*3 {return Some(y+clipped_right_width(s))}
    }
    None
}

fn finish_panel(frame: &Frame, dot: Dot, s: f32, left: u32, right: u32, top: u32,
    cap: bool, marker: bool,exclude: &[BoxRect]) -> Option<Panel> {
    let (mut last,mut gap)=(dot.y1,0);
    for y in dot.y1..(dot.y1+(700.0*s).ceil() as u32).min(frame.height) {
        let a=known_edge(frame,left,y,s,false,exclude);let b=right_edge(frame,right,y,s,exclude);
        if a==Some(true)||b==Some(true) {last=y;gap=0}
        else if a.is_some()&&b.is_some() {gap+=1}
        if gap>(10.0*s).ceil() as u32 {break}
    }
    let mut bottom=(last+1).min(frame.height);
    if bottom<top+(80.0*s).round() as u32 {return None}
    let rails_valid=|bottom:u32| {
        // A short inventory rail through the translucent header can resemble
        // a side. Require both full-height rails before choosing this candidate
        // and continue searching if it fails, as Python's current proof does.
        let ys=(top+(12.0*s).round().max(6.0) as u32
            ..bottom.saturating_sub(1+(5.0*s).round().max(4.0) as u32))
            .step_by((8.0*s).round().max(3.0) as usize);
        ys.clone().count()>=5 && [left,right].into_iter().all(|x| {
            let sample=|y|if x==right {right_edge(frame,x,y,s,exclude)}
                else {known_edge(frame,x,y,s,false,exclude)};
            let known:Vec<_>=ys.clone().filter_map(sample).collect();
            if known.len()>=4 {return known.iter().filter(|&&hit|hit).count()*100>=known.len()*55}
            // Recheck intermediate pixels only for masked, non-contradictory
            // rails. Covered pixels never contribute to the four required hits.
            if exclude.is_empty() || known.contains(&false) {return false}
            let dense=(top+(12.0*s).round().max(6.0) as u32
                ..bottom.saturating_sub(1+(5.0*s).round().max(4.0) as u32))
                .step_by((4.0*s).round().max(2.0) as usize);
            let mut hits=0;
            for hit in dense.filter_map(sample) {
                if !hit {return false}
                hits+=1;
            }
            hits>=4
        })
    };
    if cap && !rails_valid(bottom) {
        bottom=exposed_bottom(frame,left,right,top,bottom,s,exclude)?;
        if !rails_valid(bottom) {return None}
    }
    let rect=BoxRect{x:left,y:top,w:(right+(3.0*s).ceil() as u32).min(frame.width)-left,h:bottom-top};
    let (mut dark,mut all)=(0,0);
    for y in (top+6..bottom.saturating_sub(5)).step_by(13) {
        for x in (left+6..right.saturating_sub(5)).step_by(13) {
            if exclude.iter().any(|r|r.contains(x as i32,y as i32)) {continue}
            all+=1;dark+=usize::from(rgb(frame,x,y).iter().all(|v|*v<185));
        }
    }
    let bright=(dot.y0.saturating_sub(4)..(dot.y1+4).min(frame.height))
        .flat_map(|y|(dot.x1+2..right.saturating_sub(4)).map(move|x|(x,y)))
        .filter(|&(x,y)|!exclude.iter().any(|r|r.contains(x as i32,y as i32))
            &&title_light(rgb(frame,x,y)).is_some_and(|v|v>=150)).count();
    if all<24||dark*10<all*6||marker&&bright<16 {return None}
    let right_trim=if right+outer_stroke(s)>=frame.width {
        right+clipped_right_width(s)-rect.right()
    } else {0};
    Some(Panel{rect,title:BoxRect{x:dot.x0,y:dot.y0.saturating_sub((6.0*s).ceil() as u32),
        w:rect.right().saturating_sub(dot.x0),h:((dot.y1-dot.y0)+(12.0*s).ceil() as u32)
            .min(frame.height-dot.y0.saturating_sub((6.0*s).ceil() as u32))},cap,marker,right_trim})
}

pub(crate) fn around_title(frame: &Frame, name: BoxRect, s: f32) -> Option<Panel> {
    let dot=Dot{x0:name.x,y0:name.y+(name.h/2).saturating_sub(2),
        x1:name.x+5,y1:name.y+name.h/2+3};
    let panel=panel_from_header(frame,dot,s,false)?;
    (panel.cap&&panel.rect.encloses(name)).then_some(panel)
}

/// Complete one partly visible member of a current comparison family. The
/// independently capped neighbour constrains the seam/top; both current rails
/// and the dark body must still support the candidate. No title is borrowed.
pub(crate) fn fit_neighbour(frame: &Frame, candidate: Panel, anchor: Panel, s: f32) -> Option<Panel> {
    // A common top rim can also make a union of both descriptions look closed.
    // An independently framed enclosed neighbour supplies the real divider.
    if !anchor.cap||(candidate.cap&&!candidate.rect.encloses(anchor.rect)) {return None}
    let before=candidate.rect.x<anchor.rect.x;
    let left=candidate.rect.x;
    let y0=candidate.title.y+(6.0*s).ceil() as u32;
    if y0<anchor.rect.y || y0>anchor.rect.y+(96.0*s).ceil() as u32 {return None}
    let ys=(y0+(12.0*s).round() as u32..(y0+(100.0*s).round() as u32).min(frame.height))
        .step_by((6.0*s).round().max(3.0) as usize);
    let total=ys.clone().count();if total<8 {return None}
    let score=|x|ys.clone().filter(|&y|edge(frame,x,y,s,false)).count()*100/total;
    if score(left)<65 {return None}
    let lo=if before {anchor.rect.x.saturating_sub((11.0*s).ceil() as u32)}
        else {left+(anchor.rect.w as f32*0.7).floor() as u32};
    let hi=if before {anchor.rect.x.saturating_sub((3.0*s).round() as u32)}
        else {(left+(anchor.rect.w as f32*1.4).ceil() as u32).min(frame.width.saturating_sub(3))};
    let expected=if before {anchor.rect.x.saturating_sub((5.0*s).round() as u32)}
        else {left+anchor.rect.w-(3.0*s).ceil() as u32};
    let mut rights:Vec<_>=(lo..=hi).filter(|&x|x>left&&score(x)>=65).collect();
    rights.sort_by_key(|x|x.abs_diff(expected));
    for right in rights.into_iter().take(12) {
        let width=right+(3.0*s).ceil() as u32-left;
        let ratio=width as f32/anchor.rect.w as f32;
        if !(0.7..=1.4).contains(&ratio) {continue}
        if !before && (left<anchor.rect.right()||left-anchor.rect.right()>(8.0*s).ceil() as u32) {continue}
        let (mut last,mut gap)=(y0,0);
        for y in y0..(y0+(700.0*s).ceil() as u32).min(frame.height) {
            if edge(frame,left,y,s,false)||edge(frame,right,y,s,false) {last=y;gap=0} else {gap+=1}
            if gap>(10.0*s).ceil() as u32 {break}
        }
        let rect=BoxRect{x:left,y:anchor.rect.y,w:width,h:last+1-anchor.rect.y};
        if rect.h<(80.0*s).round() as u32||candidate.title.x>=rect.right() {continue}
        let (mut dark,mut all)=(0,0);
        for y in (rect.y+6..rect.bottom().saturating_sub(5)).step_by(13) {
            for x in (left+6..right.saturating_sub(5)).step_by(13) {
                all+=1;dark+=usize::from(rgb(frame,x,y).iter().all(|v|*v<185));
            }
        }
        if all>0&&dark*10>=all*6 {
            return Some(Panel{rect,title:BoxRect{w:rect.right()-candidate.title.x,..candidate.title},cap:false,right_trim:0,..candidate})
        }
    }
    None
}

pub(crate) fn export_for_title(frame: &Frame, origin: ScreenPoint, area: &Value, s: f32) -> Option<Value> {
    let x=area["x"].as_i64()?.checked_sub(i64::from(origin.x))?;
    let y=area["y"].as_i64()?.checked_sub(i64::from(origin.y))?;
    let w=u32::try_from(area["width"].as_u64()?).ok()?;
    let h=u32::try_from(area["height"].as_u64()?).ok()?;
    if x<0||y<0||x+i64::from(w)>i64::from(frame.width)||y+i64::from(h)>i64::from(frame.height) {return None}
    let name=BoxRect{x:x as u32,y:y as u32,w,h};
    let panel=around_title(frame,name,s)?;
    Some(json!({"version":1,"panel":{"x":i64::from(panel.rect.x)+i64::from(origin.x),
        "y":i64::from(panel.rect.y)+i64::from(origin.y),"width":panel.rect.w,"height":panel.rect.h},
        "title":area,"scale":s}))
}
