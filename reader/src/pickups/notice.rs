//! Isolate Classic World's native-size, shadowed log without learning the map.
//! Other fonts, scales and faint scenes continue through the general reader.
use super::{Ink, LogRow, visual_key};
use image::{GrayImage, Luma, RgbaImage};
use serde_json::json;

const HEIGHT: u32 = 11;
const MASKS: usize = 8;
const PITCH: u32 = 14;
const MIN_WIDTH: u32 = 80;

struct Stroke {
    rgb: [u8; 3],
    contrast: u8,
    opacity: u8,
    tolerance: u8,
    floor: u8,
    yellow: bool,
    strict: bool,
    bound: u8,
}

impl Stroke {
    fn contains(&self, pixel: &[u8; 4]) -> bool {
        pixel[0].min(pixel[1]) >= self.floor
            && (self.yellow || pixel[2] >= self.floor)
            && (0..3).all(|k| pixel[k].abs_diff(self.rgb[k]) <= self.tolerance)
    }
}

// At native scale ')' has two inset pixels at each end and a seven-pixel
// upright. Its shadow is one pixel down and to the right. Both move with
// the line during scrolling, independent of the scenery or the line's age.
fn stroke(image: &RgbaImage, right: u32, top: u32) -> Option<Stroke> {
    let sample = |x, y| image.get_pixel(x, y).0;
    let middle = sample(right - 1, top + 5);
    if middle[0].min(middle[1]) < 105 || middle[0].abs_diff(middle[1]) > 54 {
        return None;
    }
    let mut channels = [[0u8; HEIGHT as usize]; 3];
    let mut deltas = [0u8; 20];
    let mut blues = [0u8; 10];
    let mut bound = u8::MAX;
    let mut contrasts = [0; HEIGHT as usize];
    for dy in 0..HEIGHT {
        let x = if (2..9).contains(&dy) {
            right - 1
        } else {
            right - 2
        };
        let pixel = sample(x, top + dy);
        // The upper shoulder covers its own shadow at the turn.
        if dy != 1 {
            let shade = sample(x + 1, top + dy + 1);
            let index = if dy == 0 { 0 } else { dy as usize - 1 };
            for k in 0..2 {
                // White ink over any tile is at least alpha bright. Its
                // black shadow can be at most 255-alpha. Use all ten pairs
                // to bound the blend even on steep gradients.
                bound = bound.min(pixel[k]).min(255 - shade[k]);
                deltas[2 * index + k] = pixel[k].saturating_sub(shade[k]);
            }
            blues[index] = pixel[2].saturating_sub(shade[2]);
            contrasts[dy as usize] = pixel[0]
                .min(pixel[1])
                .saturating_sub(shade[0].max(shade[1]));
            if (0..2).any(|i| pixel[i].saturating_sub(shade[i]) < 52) {
                return None;
            }
        }
        for i in 0..3 {
            channels[i][dy as usize] = pixel[i];
        }
    }
    let rgb = channels.map(|mut channel| *channel.select_nth_unstable(5).1);
    let light = rgb[0].min(rgb[1]);
    // Faded letters carry more of the underlying terrain colour. Keep a
    // brightness floor as the tolerance grows so shadows never become ink.
    deltas.sort_unstable();
    blues.sort_unstable();
    let opacity = ((u16::from(deltas[9]) + u16::from(deltas[10])) / 2) as u8;
    let yellow = u16::from(blues[4]) + u16::from(blues[5]) < u16::from(opacity);
    let fade = if light >= 190 {
        0
    } else if yellow {
        10
    } else {
        20
    };
    let mut stroke = Stroke {
        strict: false,
        bound,
        rgb,
        opacity,
        contrast: *contrasts.select_nth_unstable(5).1,
        yellow,
        floor: light.saturating_sub(if yellow { 32 } else { 42 }),
        tolerance: 16 + fade + ((255 - light) as u16 * 38 / 100) as u8,
    };
    // Pale terrain can be the same colour as the blank interior of ')'.
    // The ten ink/shadow pairs above must still be visible. A relaxed cap
    // can only enter the exact native decoder, never whole-line OCR.
    for dy in 0..HEIGHT {
        let outer = (2..9).contains(&dy);
        let turn =
            dy == 2 && (0..2).all(|k| sample(right - 1, top + dy)[k] >= opacity.saturating_sub(6));
        if (stroke.contains(&sample(right - 1, top + dy)) || turn) != outer
            || stroke.contains(&sample(right - 2, top + dy)) == outer
        {
            if opacity < 145 {
                return None;
            }
            stroke.strict = true;
            break;
        }
    }
    Some(stroke)
}

/// Differentiate remaining ink from the moving scene using the opacity
/// measured between each closing stroke and its own (+1,+1) shadow.
fn candidates(image: &RgbaImage, top: u32, right: u32, stroke: &Stroke) -> [Vec<u16>; MASKS] {
    let mut variants: [Vec<u16>; MASKS] = std::array::from_fn(|_| Vec::with_capacity(200));
    let mut gaps = [0usize; MASKS];
    let alpha = u16::from(stroke.opacity);
    let remaining = 255 - alpha;
    let overlap = (alpha + remaining * remaining / 255 + 8).min(255) as u8;
    for x in (right.saturating_sub(615)..right).rev() {
        let mut bits = [0u16; MASKS];
        let mut next = [0u16; MASKS];
        for (i, columns) in variants.iter().enumerate() {
            next[i] = columns.last().copied().unwrap_or(0) >> 1;
        }
        for y in 0..HEIGHT {
            let pixel = image.get_pixel(x, top + y).0;
            let bit = 1u16 << y;
            if stroke.contains(&pixel) {
                bits[0] |= bit
            }
            // On nearly uniform, bright tiles use the exact colour of the cap.
            let [r, g, b, _] = pixel;
            if stroke.opacity >= 145 && (0..3).all(|k| pixel[k].abs_diff(stroke.rgb[k]) <= 2) {
                bits[5] |= bit;
            }
            let channels = if stroke.yellow { 2 } else { 3 };
            let light = if stroke.yellow {
                r.min(g)
            } else {
                r.min(g).min(b)
            };
            let shade = image.get_pixel(x + 1, top + y + 1).0;
            if stroke.bound >= 155 {
                let required = stroke.bound - 10;
                if light >= required && (!stroke.yellow || b <= 255 - required + 48) {
                    bits[6] |= bit;
                    // An interior diagonal can overlap another stroke. All
                    // terminal pixels must have their own black shadow.
                    if next[7] & bit != 0 || shade[..3].iter().all(|&v| v <= 255 - required) {
                        bits[7] |= bit;
                    }
                }
            }
            if light < stroke.opacity.saturating_sub(6)
                || (stroke.yellow && r.min(g).saturating_sub(b) < stroke.opacity / 4)
            {
                continue;
            }
            let delta = (0..channels)
                .map(|c| pixel[c].saturating_sub(shade[c]))
                .min()
                .unwrap();
            // Unblended world tiles often sit on a 4-bit palette. Never
            // discard those colors on the ordinary or bright-background pass.
            if r % 17 != 0 || g % 17 != 0 || b % 17 != 0 {
                bits[1] |= bit;
                if next[2] & bit != 0 || delta >= stroke.opacity.saturating_sub(64) {
                    bits[2] |= bit;
                }
            }
            // On bright maps, foreground may be nearly as light as the map.
            // Follow a diagonal run backwards from its last dark shadow.
            // Overlapping ink sits over the previous glyph's shadow.
            let shade_peak = shade[0].max(shade[1]);
            let terminal = u16::from(shade_peak) <= remaining + 8 && delta >= stroke.opacity / 2;
            if terminal || (next[3] & bit != 0 && shade_peak <= overlap) {
                bits[3] |= bit;
            }
            // A single blended text layer keeps the same colour at a
            // diagonal joint. Follow that chain separately from overlaps.
            if terminal || (next[4] & bit != 0 && bits[0] & bit != 0) {
                bits[4] |= bit;
            }
        }
        for i in 0..MASKS {
            if gaps[i] >= 15 {
                continue;
            }
            gaps[i] = if bits[i] == 0 { gaps[i] + 1 } else { 0 };
            variants[i].push(bits[i]);
        }
        if gaps.iter().all(|n| *n >= 15) {
            break;
        }
    }
    for (columns, gap) in variants.iter_mut().zip(gaps) {
        columns.truncate(columns.len() - gap);
        columns.reverse();
    }
    variants
}

fn viable(columns: &[u16]) -> bool {
    (MIN_WIDTH as usize..=600).contains(&columns.len())
        && columns.ends_with(&[1539, 508])
        && columns.iter().filter(|&&c| c != 0).count() * 2 >= columns.len()
        && columns.iter().map(|c| c.count_ones()).sum::<u32>() >= columns.len() as u32
}

// Capture both the light glyph pixels and the end of each diagonal
// shadow. A white background can hide the former but cannot supply the latter.
fn silhouette(image: &RgbaImage, top: u32, right: u32, stroke: &Stroke) -> Option<Vec<u16>> {
    if stroke.bound < 150 {
        return None;
    }
    let low = stroke.bound.saturating_sub(12);
    let mut light = Vec::new();
    let mut shadow = Vec::new();
    let mut gap = 0;
    for x in (right.saturating_sub(615)..right).rev() {
        let mut ink = 0;
        let mut dark = 0;
        for y in 0..HEIGHT {
            let rgb = image.get_pixel(x, top + y).0;
            if rgb[0] >= low
                && rgb[1] >= low
                && if stroke.yellow {
                    rgb[2] <= 255 - low + 48
                } else {
                    rgb[2] >= low
                }
            {
                ink |= 1 << y;
                if image.get_pixel(x + 1, top + y + 1).0[..3]
                    .iter()
                    .all(|&v| v <= 255 - low)
                {
                    dark |= 1 << y;
                }
            }
        }
        light.push(ink);
        shadow.push(dark);
        gap = if dark == 0 { gap + 1 } else { 0 };
        if gap >= 15 {
            break;
        }
    }
    light.reverse();
    shadow.reverse();
    super::lettering::read_silhouette(&light, &shadow)
}

fn isolate(
    image: &RgbaImage,
    top: u32,
    right: u32,
    stroke: Stroke,
    masks: &mut [GrayImage; 4],
) -> Option<LogRow> {
    use super::lettering::{self, Number};
    let variants = candidates(image, top, right, &stroke);
    let mut selected = None;
    let mut recognized = None;
    let mut units = None;
    let mut item = None;
    let mut damaged = false;
    let mut conflict = false;
    let mut exact_number = false;
    for columns in variants.iter().filter(|c| viable(c)) {
        selected.get_or_insert(columns);
        match lettering::read_number(columns) {
            Number::Read(value) => {
                if recognized.as_ref().is_some_and(|old| old != &value) || units.is_some() {
                    conflict = true;
                } else if recognized.is_none() || !exact_number {
                    exact_number = lettering::numeric(columns).is_some();
                    recognized = Some(value);
                    selected = Some(columns);
                }
            }
            Number::Incomplete => damaged = true,
            Number::Other => {
                if let Some((category, count, name)) = lettering::item_units(columns) {
                    if let Some(quantity) = count {
                        let candidate = (category, quantity);
                        if units.is_some_and(|old| old != candidate) || recognized.is_some() {
                            conflict = true;
                        } else if units.is_none() {
                            units = Some(candidate);
                            selected = Some(columns);
                        }
                        if let Some(value) = super::item_letters::decode(name, category, quantity) {
                            if item.as_ref().is_some_and(|old| old != &value) {
                                conflict = true;
                            } else if item.is_none() {
                                item = Some(value);
                                selected = Some(columns);
                            }
                        }
                    } else {
                        damaged = true;
                    }
                }
            }
        }
    }
    let outline;
    if !conflict
        && !exact_number
        && item.is_none()
        && let Some(shape) = silhouette(image, top, right, &stroke)
    {
        outline = shape;
        if let Some(value) = lettering::numeric(&outline) {
            if stroke.yellow && value.kind != "party_exp" {
                return None;
            }
            conflict = units.is_some() || recognized.as_ref().is_some_and(|old| old != &value);
            recognized = Some(value);
        } else {
            if stroke.yellow {
                return None;
            }
            let (category, count, name) = lettering::item_units(&outline)?;
            conflict = recognized.is_some()
                || units.is_some_and(|old| Some(old) != count.map(|n| (category, n)));
            item = Some(super::item_letters::decode(name, category, count?)?);
        }
        selected = Some(&outline);
    }
    let columns = selected?;
    let width = columns.len() as u32;
    let left = right - width;
    let ink = if stroke.yellow {
        Ink::FocusedYellow
    } else {
        Ink::FocusedWhite
    };
    let mask = &mut masks[ink as usize];
    let patch = GrayImage::from_fn(width, HEIGHT, |x, y| {
        let value = if columns[x as usize] & (1 << y) != 0 {
            255
        } else {
            0
        };
        mask.put_pixel(left + x, top + y, Luma([value]));
        Luma([255 - value])
    });
    let visual = visual_key(&patch);
    let evidence = json!({"key":format!("visual:{visual}"),"mesos":null,"kind":"unknown","inkContrast":stroke.contrast,
        "rect":{"x":left,"y":top,"width":width,"height":HEIGHT},"visualKey":visual});
    let mut row = LogRow {
        top,
        bottom: top + HEIGHT,
        right,
        contrast: Some(stroke.contrast),
        units,
        starts: vec![],
        ink,
        found: None,
        evidence: Some(evidence),
    };
    if conflict {
        return Some(row);
    }
    if let Some(value) = recognized.or(item) {
        row.found = Some(super::PickupLogReader::recognized(
            &row, left, visual, value,
        ));
    } else if stroke.strict {
        return None;
    } else if !damaged || units.is_some() {
        row.starts.push(left);
    }
    Some(row)
}

pub(super) fn rows(image: &RgbaImage, masks: &mut [GrayImage; 4]) -> (Vec<LogRow>, bool) {
    // Read the rightmost coherent stack first. Restrict subsequent candidates
    // to the native pitch and column so unrelated UI below it can't spend OCR.
    let (w, h) = image.dimensions();
    let mut cap_seen = false;
    for right in (w - 48..=w - 3).rev() {
        let mut result = Vec::new();
        for top in (0..h - HEIGHT).rev() {
            if result
                .last()
                .is_some_and(|last: &LogRow| (last.top - top) % PITCH != 0)
            {
                continue;
            }
            if let Some(mut ink) = stroke(image, right, top) {
                cap_seen = true;
                ink.strict |= right < w - 32;
                if let Some(row) = isolate(image, top, right, ink, masks) {
                    result.push(row);
                }
            }
            if result.len() == 24 {
                break;
            }
        }
        if !result.is_empty() {
            result.reverse();
            return (result, true);
        }
    }
    (vec![], cap_seen)
}
