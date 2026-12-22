//! Lossless integer and 3:2 pixel replication in the pickup crop.
//! Arbitrarily filtered or resampled text stays on the general OCR path.
use super::notice;
use image::{GrayImage, RgbaImage};
use serde_json::{Value, json};

struct Grid {
    step: u32,
    x: u32,
    y: u32,
}
impl Grid {
    fn x(&self, i: u32) -> u32 {
        self.x + i * self.step / 2
    }
    fn y(&self, i: u32) -> u32 {
        self.y + i * self.step / 2
    }

    // Do not allocate a downsampled frame for scenery or ordinary
    // fonts. Require the complete tall spine and both shoulders first.
    fn has_ending(&self, image: &RgbaImage, w: u32, h: u32) -> bool {
        let strong = |x, y| {
            let p = image.get_pixel(self.x(x), self.y(y));
            if p[0].min(p[1]) < 155 {
                return false;
            }
            let q = image.get_pixel(self.x(x + 1), self.y(y + 1));
            p[0].saturating_sub(q[0]) >= 90 && p[1].saturating_sub(q[1]) >= 90
        };
        for right in (w - 48..=w - 3).rev() {
            for top in (0..h - 11).rev() {
                if strong(right - 1, top + 5)
                    && strong(right - 2, top)
                    && strong(right - 2, top + 10)
                    && strong(right - 2, top + 9)
                    && (2..9).all(|n| strong(right - 1, top + n))
                {
                    return true;
                }
            }
        }
        false
    }

    fn read(&self, image: &RgbaImage) -> Option<Value> {
        let w = (image.width() - self.x) * 2 / self.step;
        let h = (image.height() - self.y) * 2 / self.step;
        if w < 90 || h < 13 || !self.has_ending(image, w, h) {
            return None;
        }
        let small = RgbaImage::from_fn(w, h, |x, y| *image.get_pixel(self.x(x), self.y(y)));
        let mut masks = std::array::from_fn(|_| GrayImage::new(w, h));
        let (rows, _) = notice::rows(&small, &mut masks);
        if rows.is_empty() {
            return None;
        }
        let mut lines = Vec::with_capacity(rows.len());
        for row in rows {
            let mut line = row.found?;
            let left = line["rect"]["x"].as_u64()? as u32;
            // A misaligned grid can erase a digit. Verify every input
            // pixel across the full line and the shadow, even the gaps.
            for y in row.top..=row.bottom {
                for x in left.saturating_sub(1)..=row.right {
                    let source = small.get_pixel(x, y);
                    for py in self.y(y)..self.y(y + 1) {
                        for px in self.x(x)..self.x(x + 1) {
                            if image.get_pixel(px, py) != source {
                                return None;
                            }
                        }
                    }
                }
            }
            // Association uses the 14-pixel logical pitch. Exclusion masks
            // are in physical pixels and must use the original bounds.
            line["screenRect"] = json!({"x":self.x(left),"y":self.y(row.top),
                "width":self.x(row.right)-self.x(left),"height":self.y(row.bottom)-self.y(row.top)});
            lines.push(line);
        }
        Some(json!({"valid":true,"state":"readable","partial":false,"lines":lines}))
    }
}

pub(super) fn read(image: &RgbaImage) -> Option<Value> {
    for (step, phases) in [(4, 2), (3, 3)] {
        for x in 0..phases {
            for y in 0..phases {
                if let Some(rows) = (Grid { step, x, y }).read(image) {
                    return Some(rows);
                }
            }
        }
    }
    None
}
