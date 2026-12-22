//! Reads only a caller-supplied, bounded crop of the visible pickup log.
mod item_letters;
mod lettering;
mod notice;
mod retrospect;
mod scaled;
mod trail;
use image::{GrayImage, Luma, RgbaImage};
use minerva_core::Frame;
use serde_json::{Value, json};
use std::collections::{HashMap, hash_map::DefaultHasher};
use std::hash::{Hash, Hasher};
use std::ops::Range;
use std::time::{Duration, Instant};

const MAX_OCR_CALLS: usize = 4;
const OCR_BUDGET: Duration = Duration::from_millis(50);
const MAX_CACHE_ENTRIES: usize = 256;
type PatchKey = (u32, u32, Vec<u8>, bool);

#[derive(Clone, Debug, PartialEq)]
struct Message {
    key: String,
    mesos: Option<u32>,
    kind: &'static str,
    item: Option<ItemReceipt>,
}

#[derive(Clone, Debug, PartialEq, serde::Serialize)]
struct ItemReceipt {
    name: String,
    category: &'static str,
    quantity: u32,
}

#[derive(Clone, Debug, PartialEq)]
struct ReceiptLabel {
    name: String,
    category: &'static str,
}

#[derive(Clone, Debug, PartialEq)]
enum PatchRead {
    Found(Message),
    RetryItem(ReceiptLabel),
    Failed,
}

#[derive(Default)]
pub struct PickupLogReader {
    cache: HashMap<PatchKey, CachedMessage>,
    cache_clock: u64,
    meso_prefixes: Vec<GrayImage>,
    scene: crate::pickup_scene::PickupScene,
    trail: trail::Trail,
    history: retrospect::History,
}

struct CachedMessage {
    value: PatchRead,
    used: u64,
}

struct LogRow {
    units: Option<(&'static str, u32)>,
    contrast: Option<u8>,
    top: u32,
    bottom: u32,
    right: u32,
    starts: Vec<u32>,
    ink: Ink,
    found: Option<Value>,
    evidence: Option<Value>,
}

impl LogRow {
    // An exact multiplier and category in this frame constrain both cached
    // readings and fresh model output. They never supply the name.
    fn accepts(&self, message: &Message) -> bool {
        self.units.is_none_or(|(category, quantity)| {
            message.item.as_ref().is_some_and(|item| {
                item.category == category && item.quantity == quantity
            })
        })
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Ink {
    White,
    Yellow,
    FocusedWhite,
    FocusedYellow,
}

impl Ink {
    fn pixels(self, masks: &[GrayImage; 4]) -> &GrayImage {
        &masks[self as usize]
    }
}

struct LogBand {
    rows: Range<u32>,
    ink: Ink,
    right: Option<u32>,
}

struct PendingPatch {
    key: PatchKey,
    pixels: GrayImage,
    left: u32,
    visual: String,
    retry_item: Option<ReceiptLabel>,
}

fn amount(text: &str) -> Option<u32> {
    if text.is_empty() || !text.bytes().all(|b| b.is_ascii_digit() || b == b',') {
        return None;
    }
    let groups = text.split(',').collect::<Vec<_>>();
    if groups.len() > 1
        && (groups[0].is_empty() || groups[0].len() > 3 || groups[1..].iter().any(|s| s.len() != 3))
    {
        return None;
    }
    let digits = text.replace(',', "");
    if digits.len() > 1 && digits.starts_with('0') {
        return None;
    }
    let value = digits.parse::<u32>().ok()?;
    (value > 0 && value <= 2_147_483_647).then_some(value)
}

fn normalized_message(text: &str) -> String {
    text.trim()
        .trim_end_matches('.')
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
}

fn receipt_suffix(text: &str) -> Option<(&str, &'static str)> {
    let (receipt, category) = text.strip_suffix(')')?.rsplit_once(" earned. (")?;
    let category = match category {
        "etc" => "etc",
        "use" => "use",
        "equip" => "equip",
        "setup" => "setup",
        "cash" => "cash",
        _ => return None,
    };
    Some((receipt, category))
}

fn message(original: &str) -> Option<Message> {
    let text = original.to_ascii_lowercase();
    for (prefix, kind) in [
        ("you have gained mesos (+", "meso"),
        ("you received exp (+", "exp"),
        ("you have gained experience (+", "exp"),
        ("bonus exp for party (+", "party_exp"),
    ] {
        if let Some(value) = text.strip_prefix(prefix).and_then(|s| s.strip_suffix(')')) {
            let value = amount(value)?;
            return Some(Message {
                key: format!("{}:{value}", if kind == "meso" { "mesos" } else { kind }),
                mesos: (kind == "meso").then_some(value),
                kind,
                item: None,
            });
        }
    }
    let (receipt, category) = receipt_suffix(&text)?;
    let number_at = receipt
        .trim_end_matches(|c: char| c.is_ascii_digit() || c == ',')
        .len();
    let quantity = amount(&receipt[number_at..])?;
    let before = &receipt[..number_at];
    let name = if let Some(name) = before
        .strip_suffix('x')
        .or_else(|| before.strip_suffix('?'))
    {
        // At native UI scale OCR can mistake the isolated x marker for '?'.
        // The number itself must still be literal and the whole receipt must parse.
        name.trim_end()
    } else {
        let name = before.strip_suffix(' ')?;
        name.strip_suffix(" x").unwrap_or(name).trim_end()
    };
    // Reject chat/sender prefixes. Scroll tiers are the native receipt names
    // that contain a colon, and only their exact suffixes are accepted here.
    if let Some((scroll, tier)) = name.split_once(':') {
        if category != "use"
            || !scroll.ends_with(" scroll")
            || !matches!(tier.trim(), "lesser" | "intermediate" | "greater" | "chaos")
        {
            return None;
        }
    }
    if !(2..=120).contains(&name.chars().count())
        || !name.chars().any(char::is_alphabetic)
        || name.chars().any(char::is_control)
        || name.len() > 160
    {
        return None;
    }
    Some(Message {
        key: format!("item:{category}:{name}:{quantity}"),
        mesos: None,
        kind: "item",
        item: Some(ItemReceipt {
            name: original[..name.len()].to_owned(),
            category,
            quantity,
        }),
    })
}

fn read_patch(text: &str, retry: Option<&ReceiptLabel>) -> PatchRead {
    let original = normalized_message(text);
    let value = message(&original);
    if let Some(label) = retry {
        return value
            .filter(|message| {
                message.item.as_ref().is_some_and(|item| {
                    item.category == label.category && item.name.eq_ignore_ascii_case(&label.name)
                })
            })
            .map_or(PatchRead::Failed, PatchRead::Found);
    }
    if let Some(value) = value {
        return PatchRead::Found(value);
    }
    // A letter in the quantity spot never supplies an amount. Try a different
    // raster scale once, only when the receipt suffix and its item label survived.
    if let Some((receipt, category)) = receipt_suffix(&original.to_ascii_lowercase())
        && let Some(name) = receipt
            .strip_suffix("xl")
            .or_else(|| receipt.strip_suffix("?l"))
            .map(str::trim_end)
        && (2..=120).contains(&name.len())
        && name.bytes().any(|byte| byte.is_ascii_alphabetic())
    {
        return PatchRead::RetryItem(ReceiptLabel {
            name: name.to_owned(),
            category,
        });
    }
    PatchRead::Failed
}

/// Restrict ink to neutral/yellow pixels with a nearby darker outline. Relative
/// contrast retains the game font as it fades, without treating flat panels or
/// uniformly bright scenery as letters.
fn ink_components(image: &RgbaImage, x: u32, y: u32) -> [u8; 4] {
    let p = image.get_pixel(x, y).0;
    let brightness = p[0].min(p[1]);
    if brightness < 32 && p[2] < 32 {
        return [0; 4];
    }
    let mut outline = 255;
    let mut blue_outline = 255;
    for dy in -2i32..=2 {
        for dx in -2i32..=2 {
            let nx = x as i32 + dx;
            let ny = y as i32 + dy;
            if nx >= 0 && ny >= 0 && nx < image.width() as i32 && ny < image.height() as i32 {
                let q = image.get_pixel(nx as u32, ny as u32).0;
                outline = outline.min(q[0].max(q[1]).max(q[2]));
                blue_outline = blue_outline.min(q[2]);
            }
        }
    }
    // White glyphs change R/G hue as they fade over brown scenery. Local blue
    // contrast preserves their exact shape; keep yellow EXP ink separate.
    let white = if p[2] >= 32 && p[2].saturating_sub(blue_outline) >= 18 {
        p[2]
    } else {
        0
    };
    let yellow = if white != 0
        || brightness < 32
        || p[0].abs_diff(p[1]) > brightness / 8 + 8
        || p[2] > p[0].saturating_add(35)
        || outline > 80
        || brightness.saturating_sub(outline) < 18
    {
        0
    } else {
        brightness
    };
    // A permissive contrast mask can join every row on textured maps. Keep
    // a second pair for those regions. Foreground white remains near-neutral
    // as it blends over the game's 4-bit scenery palette; flat palette
    // steps in that range usually belong to the map. Keep bright opaque
    // glyphs too. Neither focused mask borrows pixels from the other colour.
    let (red, green, blue) = (p[0], p[1], p[2]);
    let spread = red.max(green).max(blue) - red.min(green).min(blue);
    let blended = [red, green, blue].iter().any(|value| value % 17 != 0);
    let focused_white = white >= 95 && spread <= 26 && (blue >= 221 || blended);
    let focused_yellow = brightness >= 82
        && red.abs_diff(green) <= 22
        && brightness.saturating_sub(blue) >= 40
        && brightness.saturating_sub(outline) >= 22;
    [
        white,
        yellow,
        255 * u8::from(focused_white),
        255 * u8::from(focused_yellow),
    ]
}

fn bands_from(
    mask: &GrayImage,
    columns: Range<u32>,
    start: usize,
    sustain: usize,
    blank_limit: u32,
) -> Vec<Range<u32>> {
    let row_has_ink = |y, minimum| {
        let offset = y as usize * mask.width() as usize;
        mask.as_raw()[offset + columns.start as usize..offset + columns.end as usize]
            .iter()
            .filter(|&&pixel| pixel != 0)
            .take(minimum)
            .count()
            == minimum
    };
    let mut result = Vec::new();
    let mut y = 0;
    while y < mask.height() {
        if !row_has_ink(y, start) {
            y += 1;
            continue;
        }
        let top = y;
        let mut bottom = y + 1;
        let mut blank = 0;
        y += 1;
        while y < mask.height() && blank < blank_limit {
            if row_has_ink(y, sustain) {
                bottom = y + 1;
                blank = 0;
            } else {
                blank += 1;
            }
            y += 1;
        }
        if bottom - top >= 6 {
            result.push(top..bottom);
        }
    }
    result
}

fn bands(mask: &GrayImage) -> (Vec<Range<u32>>, Vec<Range<u32>>) {
    // The last few glyphs sit beyond most world artwork. Use them to separate
    // rows; still OCR the complete row, including its strict system prefix.
    let scan = |width| {
        bands_from(
            mask,
            mask.width().saturating_sub(width)..mask.width(),
            3,
            2,
            3,
        )
    };
    let (mut rows, merged): (Vec<_>, Vec<_>) =
        scan(96).into_iter().partition(|rows| rows.len() <= 28);
    if rows.is_empty() {
        rows = scan(320)
            .into_iter()
            .filter(|rows| rows.len() <= 28)
            .collect();
    }
    (rows, merged)
}

fn closing_stroke(mask: &GrayImage, rows: &Range<u32>, columns: Range<u32>) -> Option<u32> {
    // The right-aligned closing parenthesis is common to every supported
    // system line. Seek its inset ends and outboard middle, at the observed
    // line height. This keeps long rails and bright icons out of the row list.
    let shoulder = (rows.len() as u32).div_ceil(6);
    let upper = rows.start + shoulder;
    let lower = rows.end - shoulder;
    columns.rev().find_map(|x| {
        let ink = |xx, y| mask.get_pixel(xx, y).0[0] != 0;
        let middle = (upper..lower).filter(|&y| ink(x, y)).count();
        let inset_end = |end: Range<u32>| {
            end.clone().any(|y| (x - 3..x).any(|xx| ink(xx, y)))
                && end.filter(|&y| ink(x, y)).count() < shoulder as usize
        };
        (middle * 3 >= (lower - upper) as usize * 2
            && inset_end(rows.start..upper)
            && inset_end(lower..rows.end))
        .then_some(x + 1)
    })
}

fn recover_bands(mask: &GrayImage, ink: Ink, suspects: &[Range<u32>]) -> Vec<LogBand> {
    let width = mask.width();
    // The verified game crop can include a gutter beyond the UI. Scan enough
    // of its right edge to find the same closing stroke inside that gutter.
    let columns = width - 32..width - 4;
    let contains = |block: &Range<u32>, rows: &Range<u32>| {
        block.start <= rows.start && rows.end <= block.end
    };
    let recover = |rows: Range<u32>, centers: Range<u32>| {
        if !(7..=22).contains(&rows.len())
            || !suspects.iter().any(|block| contains(block, &rows))
        {
            return None;
        }
        let right = closing_stroke(mask, &rows, centers)?;
        Some(LogBand {
            rows,
            ink,
            right: Some(right),
        })
    };
    let wide = bands_from(mask, columns.clone(), 1, 1, 1);
    let mut recovered = wide
        .iter()
        .filter_map(|rows| recover(rows.clone(), columns.clone()))
        .collect::<Vec<_>>();

    // Bright scenery just outside the text can join an entire stack even in
    // the focused mask. Look for independently shaped endings in one narrow
    // column lane inside such a block. Quiet gaps on the text side keep
    // scenery that also crosses the receipt from opening more OCR work.
    if wide.iter().any(|block| block.len() > 22) {
        let aligned = columns
            .map(|x| {
                let clear_gap = |y: u32| {
                    let start = (y * width + x - 70) as usize;
                    let end = (y * width + x + 1) as usize;
                    mask.as_raw()[start..end]
                        .iter()
                        .filter(|&&pixel| pixel != 0)
                        .take(3)
                        .count()
                        < 3
                };
                bands_from(mask, x - 3..x + 1, 1, 1, 1)
                    .into_iter()
                    .filter(|rows| {
                        wide.iter()
                            .any(|block| block.len() > 22 && contains(block, rows))
                            && (rows.start.saturating_sub(2)..rows.start).any(clear_gap)
                            && (rows.end..(rows.end + 2).min(mask.height())).any(clear_gap)
                    })
                    .filter_map(|rows| recover(rows, x..x + 1))
                    .collect::<Vec<_>>()
            })
            .max_by_key(Vec::len)
            .unwrap_or_default();
        if aligned.len() >= 2 {
            recovered.extend(aligned);
        }
    }
    recovered
}

fn retain_aligned_recoveries(rows: &mut Vec<LogBand>) {
    let matches = |right: u32, row: &LogBand| row.right.is_some_and(|edge| right.abs_diff(edge) <= 1);
    let best = rows.iter().filter_map(|row| row.right).map(|right| {
        let support = rows.iter().filter(|row| matches(right, row)).count();
        (support, right)
    }).max();
    if let Some((support, right)) = best
        && support >= 2
        && support > rows.len() - support
    {
        // One lane supported by multiple visible endings takes precedence
        // over scattered scenery strokes. Solitary receipts still get OCR.
        rows.retain(|row| matches(right, row));
    }
}

fn normalized_patch(strength: &GrayImage, x: u32, y: u32, width: u32, height: u32) -> GrayImage {
    let peak = (y..y + height)
        .flat_map(|yy| (x..x + width).map(move |xx| strength.get_pixel(xx, yy).0[0]))
        .max()
        .unwrap_or(0);
    let threshold = (u16::from(peak) * 40 / 100).max(18) as u8;
    GrayImage::from_fn(width, height, |xx, yy| {
        Luma([if strength.get_pixel(x + xx, y + yy).0[0] >= threshold {
            0
        } else {
            255
        }])
    })
}

fn visual_key(patch: &GrayImage) -> String {
    let mut hash = DefaultHasher::new();
    (patch.width(), patch.height(), patch.as_raw()).hash(&mut hash);
    format!("{:016x}", hash.finish())
}

impl PickupLogReader {
    pub fn set_context(&mut self, context: Option<[u64; 3]>) {
        self.scene.set_context(context);
        self.trail.set_context(context);
        self.history.set_context(context);
    }

    fn cached(&mut self, key: &PatchKey) -> Option<PatchRead> {
        let entry = self.cache.get_mut(key)?;
        self.cache_clock += 1;
        entry.used = self.cache_clock;
        Some(entry.value.clone())
    }

    fn remember(&mut self, key: PatchKey, value: PatchRead) {
        if matches!(&value, PatchRead::Found(message) if message.mesos.is_some()) {
            let width = (key.0 * 2 / 3).min(120);
            let prefix =
                GrayImage::from_fn(width, key.1, |x, y| Luma([key.2[(y * key.0 + x) as usize]]));
            if !self.meso_prefixes.contains(&prefix) {
                if self.meso_prefixes.len() >= 4 {
                    self.meso_prefixes.remove(0);
                }
                self.meso_prefixes.push(prefix);
            }
        }
        if self.cache.len() >= MAX_CACHE_ENTRIES && !self.cache.contains_key(&key) {
            // Moving scenery creates many distinct failed masks. Evict one
            // failed/old mask, never flush all of the proven pickup amounts.
            let oldest = self
                .cache
                .iter()
                .min_by_key(|(_, entry)| (matches!(entry.value, PatchRead::Found(_)), entry.used))
                .map(|(key, _)| key.clone());
            if let Some(oldest) = oldest {
                self.cache.remove(&oldest);
            }
        }
        self.cache_clock += 1;
        self.cache.insert(
            key,
            CachedMessage {
                value,
                used: self.cache_clock,
            },
        );
    }

    fn advance(&mut self, row: &mut LogRow, masks: &[GrayImage; 4]) -> Option<PendingPatch> {
        let strength = row.ink.pixels(masks);
        let mut pending = None;
        let mut deferred = Vec::new();
        while let Some(left) = row.starts.pop() {
            let patch = normalized_patch(
                strength,
                left,
                row.top,
                row.right - left,
                row.bottom - row.top,
            );
            let key = (patch.width(), patch.height(), patch.as_raw().clone(), row.ink == Ink::FocusedWhite);
            let visual = visual_key(&patch);
            let retry_item = match self.cached(&key) {
                Some(PatchRead::Found(value)) => {
                    if !row.accepts(&value) {
                        continue;
                    }
                    row.found = Some(Self::recognized(row, left, visual, value));
                    return None;
                }
                Some(PatchRead::Failed) => continue,
                Some(PatchRead::RetryItem(label)) => Some(label),
                None => None,
            };
            if pending.is_none() {
                pending = Some(PendingPatch {
                    key,
                    pixels: patch,
                    left,
                    visual,
                    retry_item,
                });
            } else {
                deferred.push(left);
            }
        }
        row.starts = deferred.into_iter().rev().collect();
        pending
    }

    fn currency_hint(&self, patch: &GrayImage) -> bool {
        // Scheduling only: a prefix learned from a complete literal pickup can
        // prioritize new amounts ahead of noisy receipts. It never supplies a
        // message, amount, arrival, or proof; full ordinary OCR is still required.
        self.meso_prefixes.iter().any(|prefix| {
            patch.height() == prefix.height()
                && patch.width() >= prefix.width()
                && prefix
                    .enumerate_pixels()
                    .all(|(x, y, pixel)| patch.get_pixel(x, y) == pixel)
        })
    }

    fn recognized(row: &LogRow, left: u32, visual: String, value: Message) -> Value {
        let mut message = json!({"key":value.key,"mesos":value.mesos,"kind":value.kind,
            "rect":{"x":left,"y":row.top,"width":row.right-left,"height":row.bottom-row.top},
            "visualKey":visual});
        if let Some(contrast) = row.contrast {
            message["inkContrast"] = json!(contrast);
        }
        if let Some(item) = value.item {
            message["item"] = json!(item);
        }
        message
    }

    pub fn read(&mut self, frame: &Frame) -> Value {
        self.read_with(frame, |patch, ink, retry| {
            use image::imageops::FilterType::{CatmullRom, Nearest};
            match (ink, retry) {
                (Ink::FocusedWhite, false) => crate::text::read_scaled(patch, 2, CatmullRom),
                (Ink::FocusedWhite, true) => crate::text::read_scaled(patch, 3, CatmullRom),
                (_, true) => crate::text::read_scaled(patch, 3, Nearest),
                (_, false) => crate::text::read(patch),
            }
        })
    }

    fn read_with(
        &mut self,
        frame: &Frame,
        recognize: impl FnMut(&GrayImage, Ink, bool) -> Option<String>,
    ) -> Value {
        let started = Instant::now();
        if !(180..=720).contains(&frame.width) || !(40..=340).contains(&frame.height) {
            return json!({"valid":false,"state":"unreadable","partial":true,"lines":[]});
        }
        let Some(image) = RgbaImage::from_raw(frame.width, frame.height, frame.rgba.clone()) else {
            return json!({"valid":false,"state":"unreadable","partial":true,"lines":[]});
        };
        let mut masks = std::array::from_fn(|_| GrayImage::new(frame.width, frame.height));
        let (mut clean, cap_seen) = notice::rows(&image, &mut masks);
        if !clean.is_empty() {
            self.trail.follow(frame.at_ms, &image, &mut clean);
            let unknown = retrospect::History::pending(&clean);
            let mut result = self.recognize_rows(clean, &masks, started, false, recognize);
            self.history.observe(&image,frame.at_ms,&unknown,&mut result);
            return result;
        }
        self.trail.clear();
        self.history.clear();
        if let Some(result)=scaled::read(&image) {
            return result;
        }
        let foreground = self.scene.foreground(&image, frame.at_ms);
        let source = foreground.as_ref().map_or(&image, |view| &view.pixels);
        let mut strength = GrayImage::new(frame.width, frame.height);
        for y in 0..frame.height {
            for x in 0..frame.width {
                let samples = ink_components(source, x, y);
                for (mask, value) in masks.iter_mut().zip(samples) {
                    mask.put_pixel(x, y, Luma([value]));
                }
                strength.put_pixel(x, y, Luma([samples[0].max(samples[1])]));
            }
        }
        let edge = frame.width.saturating_sub(96);
        let (rows, merged) = bands(&strength);
        let mut suspects = merged;
        suspects.extend(rows.iter().filter(|band| band.len() >= 15).cloned());
        let mut recovered: Vec<LogBand> = Vec::new();
        if !suspects.is_empty() {
            for ink in [Ink::FocusedWhite, Ink::FocusedYellow] {
                for band in recover_bands(ink.pixels(&masks), ink, &suspects) {
                    if !recovered.iter().any(|other| {
                        other.rows.start < band.rows.end && band.rows.start < other.rows.end
                    }) {
                        recovered.push(band);
                    }
                }
            }
        }
        retain_aligned_recoveries(&mut recovered);
        let mut candidates = rows
            .into_iter()
            .filter(|band| {
                // Two adjacent receipts can fit inside the normal height
                // limit. Replace the joined band only when both rows have
                // separate closing strokes aligned to the same right edge.
                let mut inside = recovered.iter().filter(|row| {
                    band.start <= row.rows.start && row.rows.end <= band.end
                });
                let Some(first) = inside.next().and_then(|row| row.right) else {
                    return true;
                };
                !inside.any(|row| row.right.is_some_and(|right| right.abs_diff(first) <= 2))
            })
            .map(|rows| {
                let support = |ink: Ink, from| {
                    let pixels = ink.pixels(&masks);
                    rows.clone()
                        .flat_map(|y| (from..frame.width).map(move |x| (x, y)))
                        .filter(|&(x, y)| pixels.get_pixel(x, y).0[0] != 0)
                        .count()
                };
                let mut white = support(Ink::White, edge);
                let mut yellow = support(Ink::Yellow, edge);
                if white + yellow < 8 {
                    white = support(Ink::White, 0);
                    yellow = support(Ink::Yellow, 0);
                }
                let ink = if white >= 8 && white >= yellow {
                    Ink::White
                } else {
                    Ink::Yellow
                };
                LogBand {
                    rows,
                    ink,
                    right: None,
                }
            })
            .collect::<Vec<_>>();
        for band in recovered {
            if !candidates.iter().any(|other| {
                other.rows.start < band.rows.end && band.rows.start < other.rows.end
            }) {
                candidates.push(band);
            }
        }
        candidates.sort_by_key(|band| band.rows.start);
        let first = candidates.len().saturating_sub(24);
        let mut work = Vec::new();
        for band in candidates.into_iter().skip(first) {
            let (top, bottom) = (band.rows.start, band.rows.end);
            let line_strength = band.ink.pixels(&masks);
            let peak = (top..bottom)
                .flat_map(|y| (edge..frame.width).map(move |x| line_strength.get_pixel(x, y).0[0]))
                .max()
                .unwrap_or(0);
            let threshold = (u16::from(peak) * 40 / 100).max(18) as u8;
            let columns = (0..band.right.unwrap_or(frame.width))
                .filter(|&x| (top..bottom).any(|y| line_strength.get_pixel(x, y).0[0] >= threshold))
                .collect::<Vec<_>>();
            if columns.is_empty() {
                continue;
            }
            let mut starts = vec![columns[0]];
            for pair in columns.windows(2) {
                let separate_rail = band.right.is_some()
                    && pair[1] - pair[0] >= 4
                    && pair[0] - starts[starts.len() - 1] <= 4
                    && (top..bottom).all(|y| line_strength.get_pixel(pair[0], y).0[0] != 0);
                if pair[1] - pair[0] >= 15 || separate_rail {
                    starts.push(pair[1]);
                }
            }
            let right = *columns.last().unwrap() + 1;
            starts.retain(|&left| (80..=600).contains(&(right - left)));
            let Some(&left) = starts.last() else {
                continue;
            };
            // Keep every visible row as non-currency continuity evidence even
            // when recognition is deferred. A budget limit is never an empty log.
            // Use the right-aligned candidate also favored by OCR. Weak scenery
            // on the left must not change a receipt's visual key as it scrolls.
            let patch = normalized_patch(line_strength, left, top, right - left, bottom - top);
            let visual = visual_key(&patch);
            let evidence = (band.right.is_some() || right+24 >= frame.width).then(|| json!({
                "key":format!("visual:{visual}"),"mesos":null,"kind":"unknown",
                "rect":{"x":left,"y":top,"width":right-left,"height":bottom-top},"visualKey":visual}));
            work.push(LogRow {
                contrast: None,
                units: None,
                top,
                bottom,
                right,
                starts,
                ink: band.ink,
                found: None,
                evidence,
            });
        }

        let changed = foreground.as_ref().is_some_and(|view| view.changed_near_log);
        let mut result = self.recognize_rows(work, &masks, started, changed, recognize);
        // Generic OCR can see a line of scenery before the first real
        // receipt. Record only the absence of the native ending. Do not
        // promote an unreadable area to an empty log.
        if !cap_seen && result["state"] != "readable" {
            result["nativeCapAbsent"] = json!(true);
        }
        if foreground.is_none() && result["state"] == "empty" {
            self.scene.remember_empty(image, frame.at_ms);
        }
        result
    }

    fn recognize_rows(
        &mut self,
        mut work: Vec<LogRow>,
        masks: &[GrayImage; 4],
        started: Instant,
        changed: bool,
        mut recognize: impl FnMut(&GrayImage, Ink, bool) -> Option<String>,
    ) -> Value {
        // Cache lookup spans the whole log before any OCR. Newest rows get the
        // first inference, one candidate per row per round; a difficult older
        // receipt cannot monopolize the job or hide a cached amount below it.
        let mut pending = work
            .iter_mut()
            .map(|row| self.advance(row, masks))
            .collect::<Vec<_>>();
        let mut calls = 0;
        loop {
            let mut progressed = false;
            let mut order = (0..work.len()).rev().collect::<Vec<_>>();
            order.sort_by_key(|&index| {
                (
                    !pending[index]
                        .as_ref()
                        .is_some_and(|patch| self.currency_hint(&patch.pixels)),
                    work[index].ink == Ink::FocusedYellow,
                )
            });
            for index in order {
                if calls >= MAX_OCR_CALLS || started.elapsed() >= OCR_BUDGET {
                    break;
                }
                let Some(mut patch) = pending[index].take() else {
                    continue;
                };
                calls += 1;
                progressed = true;
                let value = recognize(&patch.pixels, work[index].ink, patch.retry_item.is_some())
                    .map_or(PatchRead::Failed, |text| {
                        let result = read_patch(&text, patch.retry_item.as_ref());
                        if let PatchRead::RetryItem(label) = &result
                            && lettering::single_unit(&patch.pixels, label.category)
                        {
                            let normalized = normalized_message(&text);
                            let name = &normalized[..label.name.len()];
                            let literal = format!("{name} x1 earned. ({})", label.category);
                            return read_patch(&literal, Some(label));
                        }
                        result
                    });
                let value = match value {
                    PatchRead::Found(ref message) if !work[index].accepts(message) => PatchRead::Failed,
                    other => other,
                };
                match value {
                    PatchRead::Found(value) => {
                        self.remember(patch.key, PatchRead::Found(value.clone()));
                        work[index].found = Some(Self::recognized(
                            &work[index],
                            patch.left,
                            patch.visual,
                            value,
                        ));
                    }
                    PatchRead::RetryItem(label) => {
                        self.remember(patch.key.clone(), PatchRead::RetryItem(label.clone()));
                        patch.retry_item = Some(label);
                        pending[index] = Some(patch);
                    }
                    PatchRead::Failed => {
                        self.remember(patch.key, PatchRead::Failed);
                        pending[index] = self.advance(&mut work[index], masks);
                    }
                }
            }
            if !progressed || calls >= MAX_OCR_CALLS || started.elapsed() >= OCR_BUDGET {
                break;
            }
        }
        if work.first().is_some_and(|row| row.contrast.is_some()) {
            self.trail.remember(&work, masks);
        }
        // Distinguish an exhausted OCR budget from genuinely unreadable
        // ink. Only untouched white receipt candidates may request a retry.
        let deferred = pending.iter().zip(&work).any(|(patch,row)|
            patch.is_some() && row.evidence.is_some() && matches!(row.ink, Ink::White|Ink::FocusedWhite));
        let unresolved = work.iter().any(|row| row.found.is_none())
            || (work.is_empty() && changed);
        let rows = work
            .into_iter()
            .filter_map(|row| row.found.or(row.evidence))
            .collect::<Vec<_>>();
        let state = if rows.iter().any(|row| row["kind"] != "unknown") {
            "readable"
        } else if unresolved {
            "unreadable"
        } else {
            "empty"
        };
        let mut result=json!({"valid":true,"state":state,"partial":unresolved,"lines":rows});
        if deferred {
            result["deferred"]=Value::Bool(true);
        }
        result
    }
}

#[cfg(test)]
mod tests {
    use super::{
        MAX_CACHE_ENTRIES, MAX_OCR_CALLS, PatchRead, PickupLogReader, message, normalized_patch,
        read_patch, visual_key,
    };
    use image::{GrayImage, Luma, Rgba, RgbaImage};
    use minerva_core::Frame;

    #[test]
    fn failed_scenery_masks_cannot_flush_known_pickup_amounts() {
        let mut reader = PickupLogReader::default();
        let key = (1, 1, vec![29], false);
        let known = message("You have gained mesos (+29)").unwrap();
        reader.remember(key.clone(), PatchRead::Found(known.clone()));
        for index in 0..4 * MAX_CACHE_ENTRIES {
            reader.remember((2, 1, index.to_be_bytes().to_vec(), false), PatchRead::Failed);
            assert!(reader.cache.len() <= MAX_CACHE_ENTRIES);
        }
        assert_eq!(reader.cached(&key), Some(PatchRead::Found(known)));
    }

    #[test]
    fn deferred_log_rows_remain_visible_without_unbounded_inference() {
        let pixels =
            image::load_from_memory(include_bytes!("../../tests/fixtures/pickups/budget.png"))
                .unwrap()
                .into_rgba8();
        let frame = Frame {
            width: pixels.width(),
            height: pixels.height(),
            rgba: pixels.into_raw(),
            at_ms: 0,
        };
        let mut reader = PickupLogReader::default();
        let mut calls = 0;
        let result = reader.read_with(&frame, |_, _, _| {
            calls += 1;
            None
        });
        assert!(calls > 0 && calls <= MAX_OCR_CALLS);
        assert_eq!(result["partial"], true);
        assert_eq!(result["state"], "unreadable");
        // More visible rows than the inference budget: deferred rows cannot
        // disappear, look empty, or gain a currency value from a previous page.
        let rows = result["lines"].as_array().unwrap();
        assert!(rows.len() > MAX_OCR_CALLS);
        assert!(
            rows.iter()
                .all(|row| row["kind"] == "unknown" && row["mesos"].is_null())
        );
        assert!(
            rows.windows(2)
                .all(|pair| pair[0]["rect"]["y"].as_u64() < pair[1]["rect"]["y"].as_u64())
        );
    }

    #[test]
    fn changing_dim_scenery_does_not_change_a_pending_receipt_key() {
        let clear =
            image::load_from_memory(include_bytes!("../../tests/fixtures/pickups/clear.png"))
                .unwrap()
                .into_rgba8();
        let mut scenery = clear.clone();
        for x in 210..255 {
            scenery.put_pixel(x, 20, Rgba([106, 65, 36, 255]));
        }
        let mut reader = PickupLogReader::default();
        let mut unresolved = |raster: RgbaImage| {
            let frame = Frame {
                width: raster.width(),
                height: raster.height(),
                rgba: raster.into_raw(),
                at_ms: 0,
            };
            reader.read_with(&frame, |_, _, _| None)["lines"][0].clone()
        };
        let original = unresolved(clear);
        assert_eq!(original["kind"], "unknown");
        assert_eq!(unresolved(scenery), original);
    }

    #[test]
    fn white_glyphs_keep_exact_shape_while_fading_over_colored_scenery() {
        let shape = |x, y| x % 5 == 2 && (3..13).contains(&y);
        let render = |alpha: u16| {
            let image = RgbaImage::from_fn(40, 16, |x, y| {
                let background = if x < 20 { [120u16, 70, 0] } else { [0, 0, 0] };
                let mut pixel = [0, 0, 0, 255];
                for channel in 0..3 {
                    pixel[channel] = if shape(x, y) {
                        ((255 * alpha + background[channel] * (255 - alpha)) / 255) as u8
                    } else {
                        background[channel] as u8
                    };
                }
                Rgba(pixel)
            });
            let ink = GrayImage::from_fn(40, 16, |x, y| {
                Luma([super::ink_components(&image, x, y)[0]])
            });
            normalized_patch(&ink, 0, 0, 40, 16)
        };
        let bright = render(190);
        let faded = render(40);
        assert_eq!(bright, faded);
        for (x, y, pixel) in faded.enumerate_pixels() {
            assert_eq!(pixel.0[0] == 0, shape(x, y));
        }
    }

    #[test]
    fn counts_only_complete_literal_pickup_lines() {
        let PatchRead::Found(ordinary) = read_patch("You have gained mesos (+29).", None) else {
            panic!("expected complete meso receipt");
        };
        assert_eq!(ordinary.mesos, Some(29));
        assert_eq!(ordinary.kind, "meso");
        assert_eq!(ordinary.key, "mesos:29");
        assert_eq!(
            message("You have gained mesos (+2,500,000)").unwrap().mesos,
            Some(2_500_000)
        );
        for text in [
            "29",
            "You have gained mesos (+2.5m)",
            "You have gained mesos (+2,50)",
            "Player: You have gained mesos (+29)",
            "You have gained mesos (-29)",
            "You have gained mesos (+2147483648)",
        ] {
            assert_eq!(message(text), None, "{text}");
        }
    }

    #[test]
    fn ambiguous_item_digit_requires_alternate_read_of_same_label() {
        let PatchRead::RetryItem(label) = read_patch("Blue Potion ?l earned. (Use)", None) else {
            panic!("ambiguous digit should defer the receipt");
        };
        let PatchRead::Found(receipt) = read_patch("Blue Potion ?1 earned. (Use)", Some(&label))
        else {
            panic!("literal digit and matching item should resolve the receipt");
        };
        assert_eq!(receipt.item.unwrap().quantity, 1);
        let PatchRead::Found(receipt) = read_patch("Blue Potion?1 earned. (Use)", Some(&label))
        else {
            panic!("a joined multiplier must still have a literal quantity");
        };
        assert_eq!(receipt.item.unwrap().quantity, 1);
        for text in [
            "Blue Potion xl earned. (Use)",
            "Blue Potion x1 earned. (Etc)",
            "Red Potion x1 earned. (Use)",
            "You have gained mesos (+1)",
        ] {
            assert_eq!(read_patch(text, Some(&label)), PatchRead::Failed);
        }
    }

    #[test]
    fn classic_exp_party_and_item_receipts_are_non_currency() {
        for (text, kind) in [
            ("You received EXP (+23)", "exp"),
            ("You have gained experience (+150)", "exp"),
            ("Bonus EXP for PARTY (+2)", "party_exp"),
            ("Green Mushroo... x1 earned. (Etc)", "item"),
            ("Green Mushroom 1 earned. (Etc)", "item"),
        ] {
            let parsed = message(text).unwrap();
            assert_eq!(parsed.kind, kind);
            assert_eq!(parsed.mesos, None);
        }
        for text in [
            "You received EXP (+2.5m)",
            "Bonus EXP for PARTY (+1,00)",
            "Player: Green Mushroom x1 earned. (Etc)",
            "Green Mushroom x-1 earned. (Etc)",
        ] {
            assert_eq!(message(text), None, "{text}");
        }
    }

    #[test]
    fn strict_item_receipts_preserve_names_categories_and_quantities() {
        for (line, name, category, quantity) in [
            ("Bronze Ore x2 earned. (Etc)", "Bronze Ore", "etc", 2),
            (
                "Green Mushroo... x1 earned. (Etc)",
                "Green Mushroo...",
                "etc",
                1,
            ),
            ("Silver Box 2 earned. (Etc)", "Silver Box", "etc", 2),
            ("Arrowx1,200 earned. (Use)", "Arrow", "use", 1200),
            (
                "Cape Accuracy Scroll: Greater x 1 earned. (Use)",
                "Cape Accuracy Scroll: Greater",
                "use",
                1,
            ),
        ] {
            let receipt = message(line).unwrap().item.unwrap();
            assert_eq!(
                (receipt.name.as_str(), receipt.category, receipt.quantity),
                (name, category, quantity)
            );
        }
        for text in [
            "Trader: Bronze Ore x2 earned. (Etc)",
            "Bronze Ore x0 earned. (Etc)",
            "Bronze Ore x1.2 earned. (Etc)",
            "Bronze Ore x2 earned. (Shop)",
            "Cape Accuracy Scroll: Greater x1 earned. (Etc)",
        ] {
            assert_eq!(message(text), None, "{text}");
        }
    }

    #[test]
    fn normalized_visual_key_ignores_uniform_fading_and_crop_offset() {
        let bright = GrayImage::from_fn(12, 8, |x, y| {
            Luma([if x % 3 == 1 && y > 1 { 240 } else { 0 }])
        });
        let faded = GrayImage::from_fn(20, 12, |x, y| {
            Luma([
                if (4..16).contains(&x) && (2..10).contains(&y) && (x - 4) % 3 == 1 && y > 3 {
                    70
                } else {
                    0
                },
            ])
        });
        assert_eq!(
            visual_key(&normalized_patch(&bright, 0, 0, 12, 8)),
            visual_key(&normalized_patch(&faded, 4, 2, 12, 8))
        );
    }
}
