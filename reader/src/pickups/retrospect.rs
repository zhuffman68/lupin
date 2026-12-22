//! Re-read a small unresolved native strip once a clear receipt gives us
//! its width and lane. No full frames, game state or text are retained.
use super::{Ink, LogRow, item_letters, lettering};
use image::RgbaImage;
use serde_json::{Value, json};
use std::collections::VecDeque;

const WINDOW: u64 = 250;
const CAPACITY: usize = 12;
const MAX_ATTEMPTS: usize = 3;

struct Strip {
    at: u64,
    left: u32,
    top: u32,
    width: u32,
    contrast: u8,
    visual: String,
    // Brightest permissible foreground and shadow thresholds per pixel.
    samples: Vec<(u8, u8)>,
}

#[derive(Default)]
pub(super) struct History {
    context: Option<[u64; 3]>,
    size: (u32, u32),
    previous: u64,
    strips: VecDeque<Strip>,
}

impl History {
    pub fn set_context(&mut self, context: Option<[u64; 3]>) {
        if self.context != context {
            self.clear();
            self.context = context;
        }
    }

    pub fn clear(&mut self) {
        self.strips.clear();
        self.previous = 0;
    }

    // Take only rows admitted to the original OCR pass. Ambiguous masks,
    // broken quantities, yellow EXP anchors and visual continuations cannot
    // acquire a second reading by this path.
    pub fn pending(rows: &[LogRow]) -> Vec<u32> {
        rows.iter()
            .rev()
            .filter(|r| r.ink == Ink::FocusedWhite && r.found.is_none() && !r.starts.is_empty())
            .take(6)
            .map(|r| r.top)
            .collect()
    }

    pub fn observe(&mut self, image: &RgbaImage, at: u64, eligible: &[u32], output: &mut Value) {
        if self.context.is_none() || self.size != image.dimensions() || at < self.previous {
            self.clear();
            self.size = image.dimensions();
        }
        if self.context.is_none() || at == self.previous {
            return;
        }
        self.previous = at;
        self.strips.retain(|s| at - s.at <= WINDOW);
        let Some(rows) = output["lines"].as_array_mut() else {
            self.clear();
            return;
        };
        let mut attempts = 0;
        for row in rows.iter_mut().rev() {
            if attempts >= MAX_ATTEMPTS {
                break;
            }
            if row["kind"] != "meso" && row["kind"] != "item" {
                continue;
            }
            let rect = &row["rect"];
            let top = rect["y"].as_u64().unwrap() as u32;
            let left = rect["x"].as_u64().unwrap() as u32;
            let width = rect["width"].as_u64().unwrap() as u32;
            let contrast = row["inkContrast"].as_u64().unwrap_or(0) as u8;
            let mut matches = self.strips.iter().enumerate().rev().filter(|(_, s)| {
                at - s.at >= 40
                    && s.left == left
                    && s.width == width
                    && s.top >= top
                    && (s.top - top) % 14 == 0
                    && s.contrast.saturating_add(6) >= contrast
            });
            let Some((index, strip)) = matches.next() else {
                continue;
            };
            if matches.any(|(_, s)| s.top != strip.top) {
                continue;
            }
            attempts += 1;
            let strip = self.strips.remove(index).unwrap();
            if let Some(key) = strip.read()
                && row["key"] == key
            {
                row["priorRead"] =
                    json!({"atMs":strip.at,"y":strip.top,"key":key,"visualKey":strip.visual});
            }
        }
        for row in rows.iter().rev() {
            if row["kind"] != "unknown" || row["continuation"] == true {
                continue;
            }
            let rect = &row["rect"];
            let top = rect["y"].as_u64().unwrap() as u32;
            let left = rect["x"].as_u64().unwrap() as u32;
            let width = rect["width"].as_u64().unwrap() as u32;
            let contrast = row["inkContrast"].as_u64().unwrap_or(0) as u8;
            if !eligible.contains(&top)
                || !(80..=600).contains(&width)
                || contrast < 105
                || left + width >= image.width()
                || top + 11 >= image.height()
            {
                continue;
            }
            let mut samples = Vec::with_capacity(width as usize * 11);
            for x in left..left + width {
                for y in top..top + 11 {
                    let [r, g, b, _] = image.get_pixel(x, y).0;
                    let [a, c, d, _] = image.get_pixel(x + 1, y + 1).0;
                    samples.push((r.min(g).min(b), 255 - a.max(c).max(d)));
                }
            }
            if self.strips.len() >= CAPACITY {
                self.strips.pop_front();
            }
            self.strips.push_back(Strip {
                at,
                left,
                top,
                width,
                contrast,
                visual: row["visualKey"].as_str().unwrap().to_owned(),
                samples,
            });
        }
    }
}

impl Strip {
    /// Earlier ink must independently spell the entire message. A later
    /// amount, name or quantity never participates in threshold selection.
    fn read(&self) -> Option<String> {
        let mut key = None;
        for threshold in [
            self.contrast.saturating_sub(4).max(140),
            self.contrast.saturating_sub(24).max(137),
            155,
        ] {
            let mut bright = Vec::with_capacity(self.width as usize);
            let mut shadow = Vec::with_capacity(self.width as usize);
            for column in self.samples.chunks_exact(11) {
                let (mut ink, mut dark) = (0u16, 0u16);
                for (y, &(pixel, shade)) in column.iter().enumerate() {
                    if pixel >= threshold {
                        ink |= 1 << y;
                        if shade >= threshold {
                            dark |= 1 << y;
                        }
                    }
                }
                bright.push(ink);
                shadow.push(dark);
            }
            let Some(columns) = lettering::read_silhouette(&bright, &shadow) else {
                continue;
            };
            if columns.len() != self.width as usize {
                continue;
            }
            let message = lettering::numeric(&columns).or_else(|| {
                let (kind, count, name) = lettering::item_units(&columns)?;
                item_letters::decode(name, kind, count?)
            })?;
            if key.as_ref().is_some_and(|prior| *prior != message.key) {
                return None;
            }
            key = Some(message.key);
        }
        key
    }
}
