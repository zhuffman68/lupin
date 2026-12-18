//! Separate current receipt pixels from a previously exposed game scene.
use image::{Rgba, RgbaImage};

const MAX_SHIFT: i32 = 32;
const MARGIN: i32 = 64;
const MAX_FRAME_GAP_MS: u64 = 1_200;
const BLACK: Rgba<u8> = Rgba([0, 0, 0, 255]);

pub struct Foreground {
    pub pixels: RgbaImage,
    pub changed_near_log: bool,
}

#[derive(Default)]
pub struct PickupScene {
    background: Option<RgbaImage>,
    origin: (i32, i32),
    last_at: Option<u64>,
    context: Option<[u64; 3]>,
}

fn distance(a: Rgba<u8>, b: Rgba<u8>) -> u8 {
    a[0].abs_diff(b[0])
        .max(a[1].abs_diff(b[1]))
        .max(a[2].abs_diff(b[2]))
}

fn scene_shift(
    current: &RgbaImage,
    background: &RgbaImage,
    origin: (i32, i32),
) -> Option<(i32, i32)> {
    let (width, height) = current.dimensions();
    let mut anchors = Vec::new();
    // Compare pairs of different colours across the left side of the crop.
    // Flat areas and the right-aligned receipt text cannot register a scene.
    for y in (height / 8..height - height / 8).step_by((height / 9) as usize) {
        for x in (width / 10..width / 2).step_by((width / 15) as usize) {
            let first = *current.get_pixel(x, y);
            let second = *current.get_pixel(x + 4, y + 3);
            if distance(first, second) >= 16 {
                anchors.push((x as i32, y as i32, first, second));
            }
        }
    }
    if anchors.len() < 8 {
        return None;
    }
    let score = |dx, dy| {
        anchors
            .iter()
            .filter(|&&(x, y, first, second)| {
                let agrees = |x: i32, y: i32, color| {
                    background
                        .get_pixel_checked((x + origin.0) as u32, (y + origin.1) as u32)
                        .is_some_and(|pixel| pixel[3] != 0 && distance(color, *pixel) <= 5)
                };
                agrees(x + dx, y + dy, first) && agrees(x + dx + 4, y + dy + 3, second)
            })
            .count()
    };
    let minimum = (anchors.len() * 4).div_ceil(5);
    if score(0, 0) >= minimum {
        return Some((0, 0));
    }
    let (mut best, mut runner_up) = ((0, 0, 0), 0);
    for dy in -MAX_SHIFT..=MAX_SHIFT {
        for dx in -MAX_SHIFT..=MAX_SHIFT {
            let support = score(dx, dy);
            if support > best.0 {
                runner_up = best.0;
                best = (support, dx, dy);
            } else {
                runner_up = runner_up.max(support);
            }
        }
    }
    (best.0 >= minimum && best.0 > runner_up + 1).then_some((best.1, best.2))
}

impl PickupScene {
    pub fn set_context(&mut self, context: Option<[u64; 3]>) {
        if context != self.context {
            *self = Self {
                context,
                ..Self::default()
            };
        }
    }

    pub fn remember_empty(&mut self, frame: RgbaImage, at: u64) {
        let (width, height) = frame.dimensions();
        let samples = (height / 4..height * 3 / 4).step_by(8).flat_map(|y| {
            (width - (width / 2).min(224)..width - 8)
                .step_by(8)
                .map(move |x| (x, y))
        });
        let midtones = samples
            .clone()
            .filter(|&(x, y)| (38..=235).contains(&frame.get_pixel(x, y)[2]))
            .count();
        // Keep the ordinary mask for a log with a mostly dark backdrop.
        if midtones * 3 >= samples.count() {
            let padding = 2 * MARGIN as u32;
            let mut background = RgbaImage::new(width + padding, height + padding);
            image::imageops::replace(&mut background, &frame, MARGIN.into(), MARGIN.into());
            self.background = Some(background);
            self.origin = (MARGIN, MARGIN);
            self.last_at = Some(at);
        }
    }

    pub fn foreground(&mut self, frame: &RgbaImage, at: u64) -> Option<Foreground> {
        let padding = 2 * MARGIN as u32;
        if self
            .last_at
            .is_none_or(|last| at <= last || at - last > MAX_FRAME_GAP_MS)
            || self.background.as_ref().is_some_and(|bg| {
                (bg.width() - padding, bg.height() - padding) != frame.dimensions()
            })
        {
            self.background = None;
        }
        self.last_at = Some(at);
        let background = self.background.as_mut()?;
        let Some((dx, dy)) = scene_shift(frame, background, self.origin) else {
            self.background = None;
            return None;
        };
        let (width, height) = frame.dimensions();
        let (x, y) = (self.origin.0 + dx, self.origin.1 + dy);
        self.origin = (x, y);
        if !(0..=2 * MARGIN).contains(&x) || !(0..=2 * MARGIN).contains(&y) {
            let mut moved = RgbaImage::new(background.width(), background.height());
            image::imageops::replace(
                &mut moved,
                background,
                (MARGIN - x).into(),
                (MARGIN - y).into(),
            );
            *background = moved;
            self.origin = (MARGIN, MARGIN);
        }
        let (x, y) = (self.origin.0 as u32, self.origin.1 as u32);
        let mut changed = 0;
        let mut changed_near_log = 0;
        let mut has_unseen_pixels = false;
        let pixels = RgbaImage::from_fn(width, height, |col, row| {
            let pixel = *frame.get_pixel(col, row);
            let prior = *background.get_pixel(x + col, y + row);
            if prior[3] == 0 {
                has_unseen_pixels = true;
                return BLACK;
            }
            let delta = distance(pixel, prior);
            changed += u32::from(delta > 6);
            if col >= width.saturating_sub(430) && (height / 6..height * 5 / 6).contains(&row) {
                changed_near_log += u32::from(delta > 6);
            }
            // Keep actual brightened white or yellow ink. A white stroke can
            // also darken a light backdrop when its shadow blends beneath it.
            if delta > 4
                && (pixel[2] >= 172
                    || pixel[2] >= prior[2].saturating_add(10)
                    || pixel[0].min(pixel[1]) >= prior[0].min(prior[1]).saturating_add(12))
            {
                pixel
            } else {
                BLACK
            }
        });
        if changed > width * height / 5 {
            self.background = None;
            return None;
        }
        let log_changed = changed_near_log >= 8;
        // Learn newly exposed terrain only while the overlapping log area
        // is quiet. Keep it in the margins so a reversal does not expose the
        // same strip as unknown while text is still visible.
        if has_unseen_pixels && !log_changed {
            for (col, row, pixel) in frame.enumerate_pixels() {
                let prior = background.get_pixel_mut(x + col, y + row);
                if prior[3] == 0 {
                    *prior = *pixel;
                }
            }
        }
        Some(Foreground {
            pixels,
            changed_near_log: log_changed,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn quiet_scene_can_move_beyond_the_margin_and_reverse() {
        let terrain = RgbaImage::from_fn(480, 160, |x, y| {
            let color = 60 + (((x * 43) ^ (y * 19) ^ (x * y * 7)) % 130) as u8;
            Rgba([color, color, color, 255])
        });
        let crop = |x| image::imageops::crop_imm(&terrain, x, 0, 320, 160).to_image();
        let mut scene = PickupScene::default();
        scene.remember_empty(crop(0), 1_000);
        let offsets = (1..=8).chain((0..8).rev());
        for (index, step) in offsets.enumerate() {
            let view = scene
                .foreground(&crop(step * 16), 1_150 + index as u64 * 150)
                .unwrap();
            assert!(!view.changed_near_log);
            assert!(view.pixels.pixels().all(|pixel| *pixel == BLACK));
        }
    }

    #[test]
    fn pickup_background_expires_on_context_change_or_capture_gap() {
        let frame = RgbaImage::from_fn(320, 160, |x, y| {
            let color = 60 + ((x * 43 ^ y * 19) % 130) as u8;
            Rgba([color, color, color, 255])
        });
        let mut scene = PickupScene::default();
        let context = Some([1, 2, 0]);
        scene.set_context(context);
        scene.remember_empty(frame.clone(), 1_000);
        scene.set_context(context);
        assert!(
            scene
                .foreground(&frame, 1_150)
                .unwrap()
                .pixels
                .pixels()
                .all(|pixel| *pixel == BLACK)
        );
        scene.set_context(Some([1, 2, 1]));
        assert!(scene.foreground(&frame, 1_300).is_none());

        scene.remember_empty(frame.clone(), 1_300);
        assert!(scene.foreground(&frame, 2_600).is_none());
    }
}
