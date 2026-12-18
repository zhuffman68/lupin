//! A fading line may keep its visual identity, but cannot supply a literal
//! amount or name. Keep just the immediately preceding native-sized stack.
use super::{Ink, LogRow};
use image::{GrayImage, RgbaImage};
use serde_json::Value;

const MAX_AGE_MS: u64 = 1_200;
const PITCH: u32 = 14;

struct Shape {
    y: u32,
    right: u32,
    ink: Ink,
    visual: String,
    columns: Vec<u16>,
    contrast: u8,
    since: u64,
    clear_at: u64,
    confirmed: bool,
}

#[derive(Default)]
pub(super) struct Trail {
    context: Option<[u64; 3]>,
    at: u64,
    dimensions: (u32, u32),
    rows: Vec<Shape>,
}

impl Trail {
    pub(super) fn set_context(&mut self, context: Option<[u64; 3]>) {
        if self.context != context {
            self.rows.clear();
            self.context = context;
        }
    }

    pub(super) fn clear(&mut self) {
        self.rows.clear()
    }

    /// Called after exact decoding and before slow OCR. At most one old line
    /// can claim any new position. Moving a faded line requires a separate
    /// exact, unambiguous bright anchor undergoing that same displacement.
    pub(super) fn follow(&mut self, at: u64, image: &RgbaImage, rows: &mut [LogRow]) {
        if at <= self.at || at - self.at > MAX_AGE_MS || self.dimensions != image.dimensions() {
            self.rows.clear();
        }
        self.at = at;
        self.dimensions = image.dimensions();
        if self.rows.is_empty() {
            return;
        }
        let mut shift = None;
        for row in rows.iter() {
            let Some(visual) = row.found.as_ref().and_then(|v| v["visualKey"].as_str()) else {
                continue;
            };
            let mut matches = self
                .rows
                .iter()
                .filter(|old| old.visual == visual && old.right == row.right && old.y >= row.top);
            let Some(old) = matches.next() else { continue };
            if matches.next().is_some()
                || rows
                    .iter()
                    .filter(|r| r.found.as_ref().is_some_and(|v| v["visualKey"] == visual))
                    .count()
                    != 1
            {
                continue;
            }
            let movement = old.y - row.top;
            if movement % PITCH != 0 || shift.is_some_and(|prev| prev != movement) {
                return;
            }
            shift = Some(movement);
        }
        let delta = shift.unwrap_or(0);
        for row in rows.iter_mut() {
            let Some(c) = row.contrast else { continue };
            if row.found.is_some() || c > 180 {
                continue;
            }
            let Some(old) = self.rows.iter().find(|r| {
                r.y == row.top + delta
                    && r.right == row.right
                    && r.ink == row.ink
                    && r.confirmed
                    && at - r.clear_at <= MAX_AGE_MS
                    && c <= r.contrast.saturating_add(8)
            }) else {
                continue;
            };
            let Some(evidence) = row.evidence.as_mut() else {
                continue;
            };
            let width = evidence["rect"]["width"].as_u64().unwrap_or(0) as usize;
            if old.columns.len().abs_diff(width) > 8 || evidence["visualKey"] == old.visual {
                continue;
            }
            if old.matches_fade(image, row.top, c) {
                // The old shape is a tracking hint only. In particular, no
                // amount is copied and this cannot satisfy a second reading.
                evidence["visualKey"] = Value::String(old.visual.clone());
                evidence["key"] = Value::String(format!("visual:{}", old.visual));
                evidence["continuation"] = Value::Bool(true);
                row.starts.clear();
            }
        }
    }

    pub(super) fn remember(&mut self, rows: &[LogRow], masks: &[GrayImage; 4]) {
        let mut next = Vec::with_capacity(rows.len());
        for row in rows {
            let Some(contrast) = row.contrast else {
                continue;
            };
            let Some(value) = row.found.as_ref().or(row.evidence.as_ref()) else {
                continue;
            };
            let Some(visual) = value["visualKey"].as_str() else {
                continue;
            };
            let old = self.rows.iter().position(|r| {
                r.right == row.right
                    && r.ink == row.ink
                    && r.visual == visual
                    && r.y >= row.top
                    && (r.y - row.top) % PITCH == 0
                    && contrast <= r.contrast.saturating_add(8)
            });
            if let Some(i) = old {
                let mut shape = self.rows.remove(i);
                shape.y = row.top;
                shape.contrast = contrast;
                if row.found.is_some() {
                    shape.clear_at = self.at;
                    shape.confirmed |= self.at - shape.since >= 80;
                }
                next.push(shape);
            } else if row.found.is_some() {
                let left = value["rect"]["x"].as_u64().unwrap_or(row.right as u64) as u32;
                let mask = row.ink.pixels(masks);
                let columns = (left..row.right)
                    .map(|x| {
                        let mut bits = 0u16;
                        for y in 0..11 {
                            if mask.get_pixel(x, row.top + y)[0] > 0 {
                                bits |= 1 << y
                            }
                        }
                        bits
                    })
                    .collect();
                next.push(Shape {
                    y: row.top,
                    right: row.right,
                    ink: row.ink,
                    visual: visual.to_owned(),
                    columns,
                    contrast,
                    since: self.at,
                    clear_at: self.at,
                    confirmed: false,
                });
            }
        }
        self.rows = next;
    }
}

impl Shape {
    /// Check the ends of the old diagonal ink runs against actual current
    /// down-right shadows. Positive agreement on most old ink is required
    /// even when some background pixels blend into the lettering.
    fn matches_fade(&self, image: &RgbaImage, top: u32, contrast: u8) -> bool {
        let mut checks = 0;
        let mut aligned = 0;
        let left = self.right - self.columns.len() as u32;
        for (i, &bits) in self.columns.iter().enumerate() {
            let mut ends = bits & !(self.columns.get(i + 1).copied().unwrap_or(0) >> 1);
            while ends > 0 {
                let y = top + ends.trailing_zeros();
                let x = left + i as u32;
                let p = image.get_pixel(x, y);
                let q = image.get_pixel(x + 1, y + 1);
                let gain = i32::from(p[0]) + i32::from(p[1]) - i32::from(q[0]) - i32::from(q[1]);
                aligned += usize::from(gain >= i32::from(contrast.max(36)));
                checks += 1;
                ends &= ends - 1;
            }
        }
        checks >= 50 && aligned * 100 >= checks * 96
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use image::{Luma, Rgba};
    use serde_json::json;

    fn receipt(y: u32, key: &str, contrast: u8, clear: bool) -> LogRow {
        let mut row = LogRow {
            top: y,
            bottom: y + 11,
            right: 180,
            contrast: Some(contrast),
            units: None,
            starts: vec![80],
            ink: Ink::FocusedWhite,
            found: None,
            evidence: Some(json!({"kind":"unknown", "visualKey":key,
                "rect":{"x":80,"width":100,"height":11,"y":y}})),
        };
        if clear {
            row.found = Some(json!({"kind":"meso","mesos":36,"visualKey":key,
                "rect":{"x":80,"width":100,"height":11,"y":y}}));
        }
        row
    }

    fn scene(y: u32, end: u32) -> RgbaImage {
        let mut image = RgbaImage::new(200, 100);
        for x in 80..end {
            image.put_pixel(x, y, Rgba([160, 160, 160, 255]));
        }
        image
    }

    fn history(times: &[u64]) -> Trail {
        let mut trail = Trail::default();
        trail.set_context(Some([1, 2, 3]));
        let masks = std::array::from_fn(|_| {
            GrayImage::from_fn(200, 100, |_, y| {
                Luma([if y == 46 || y == 60 { 255 } else { 0 }])
            })
        });
        for &t in times {
            let mut rows = [
                receipt(46, "older", 220, true),
                receipt(60, "newer", 220, true),
            ];
            trail.follow(t, &scene(46, 180), &mut rows);
            trail.remember(&rows, &masks);
        }
        trail
    }

    #[test]
    fn dim_continuation_requires_two_observations_and_current_shadows() {
        for (times, end, at, follows) in [
            (&[1000][..], 180, 1200, false),
            (&[1000, 1070], 180, 1200, false),
            (&[1000, 1100], 175, 1200, false),
            (&[1000, 1100], 176, 1200, true),
            (&[1000, 1100], 180, 1100, false),
            (&[1000, 1100], 180, 2301, false),
        ] {
            let mut trail = history(times);
            let mut rows = [receipt(46, "uncertain", 150, false)];
            trail.follow(at, &scene(46, end), &mut rows);
            let line = rows[0].evidence.as_ref().unwrap();
            assert!(rows[0].found.is_none());
            assert!(line.get("mesos").is_none());
            assert_eq!(line["kind"], "unknown");
            assert_eq!(line["continuation"] == true, follows);
            assert_eq!(rows[0].starts.is_empty(), follows);
        }
    }

    #[test]
    fn movement_needs_an_independent_anchor_and_same_capture_context() {
        for (anchor, context, follows) in [
            ("newer", [1, 2, 3], true),
            ("unrelated", [1, 2, 3], false),
            ("newer", [1, 2, 4], false),
            ("newer", [1, 3, 3], false),
            ("newer", [2, 2, 3], false),
        ] {
            let mut trail = history(&[1000, 1100]);
            trail.set_context(Some(context));
            let mut rows = [
                receipt(32, "uncertain", 150, false),
                receipt(46, anchor, 190, true),
            ];
            trail.follow(1200, &scene(32, 180), &mut rows);
            let result = rows[0].evidence.as_ref().unwrap();
            assert_eq!(result["visualKey"] == "older", follows);
            assert_eq!(result["continuation"] == true, follows);
            assert!(rows[0].found.is_none());
            assert_eq!(rows[1].found.as_ref().unwrap()["visualKey"], anchor);
        }
    }
}
