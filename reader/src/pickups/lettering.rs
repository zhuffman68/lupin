//! Exact column OCR for the fixed, native-sized English system text.
//! Each column is 11 bits, top pixel in bit 0. Spacing is significant.
//! Never edit-distance match digits, accept just the suffix, or supply an
//! item name from a template. Other shapes go through the regular OCR budget.
use image::GrayImage;

use super::{Message, message};

#[path = "silhouette.rs"]
mod silhouette;
pub(super) use silhouette::read as read_silhouette;

const YOU: &[u16] = &[
    3, 12, 496, 12, 3, 0, 0, 248, 260, 260, 260, 248, 0, 0, 508, 256, 256, 256, 508, 0, 0, 0, 0, 0,
];
const HAVE_GAINED_MESOS: &[u16] = &[
    511, 4, 4, 4, 508, 0, 0, 488, 292, 292, 164, 504, 256, 12, 240, 256, 240, 12, 0, 248, 292, 292,
    292, 184, 0, 0, 0, 0, 0, 1532, 1284, 1284, 1164, 1020, 0, 0, 488, 292, 292, 164, 504, 256, 0,
    509, 0, 0, 508, 4, 4, 4, 508, 0, 0, 248, 292, 292, 292, 184, 0, 0, 508, 260, 260, 260, 511, 0,
    0, 0, 0, 0, 508, 8, 4, 4, 508, 8, 4, 4, 508, 0, 0, 248, 292, 292, 292, 184, 0, 128, 412, 292,
    292, 292, 492, 0, 0, 248, 260, 260, 260, 248, 0, 128, 412, 292, 292, 292, 492, 0, 0, 0, 0, 0,
];
const RECEIVED_EXP: &[u16] = &[
    508, 4, 4, 0, 248, 292, 292, 292, 184, 0, 0, 248, 260, 260, 396, 136, 0, 248, 292, 292, 292,
    184, 0, 0, 509, 0, 12, 240, 256, 240, 12, 0, 248, 292, 292, 292, 184, 0, 0, 508, 260, 260, 260,
    511, 0, 0, 0, 0, 0, 511, 273, 273, 273, 273, 273, 0, 0, 387, 108, 24, 108, 387, 0, 0, 511, 33,
    33, 33, 33, 30, 0, 0, 0, 0, 0,
];
const BONUS_EXP_FOR_PARTY: &[u16] = &[
    511, 273, 273, 273, 283, 238, 0, 0, 248, 260, 260, 260, 248, 0, 0, 508, 4, 4, 4, 508, 0, 0,
    508, 256, 256, 256, 508, 0, 128, 412, 292, 292, 292, 492, 0, 0, 0, 0, 0, 511, 273, 273, 273,
    273, 273, 0, 0, 387, 108, 24, 108, 387, 0, 0, 511, 33, 33, 33, 33, 30, 0, 0, 0, 0, 4, 511, 5,
    0, 248, 260, 260, 260, 248, 0, 0, 508, 4, 4, 0, 0, 0, 0, 511, 33, 33, 33, 33, 30, 0, 384, 240,
    46, 33, 46, 240, 384, 0, 511, 17, 17, 17, 49, 209, 398, 0, 1, 1, 1, 511, 1, 1, 1, 0, 3, 12,
    496, 12, 3, 0, 0, 0, 0, 0,
];
const OPEN_PLUS: &[u16] = &[508, 1539, 1024, 0, 16, 16, 124, 16, 16, 0];
const CLOSE: &[u16] = &[0, 1539, 508];
const MULTIPLIER: &[u16] = &[0, 0, 0, 260, 220, 32, 476, 260];
const EARNED: &[u16] = &[
    0, 0, 0, 0, 248, 292, 292, 292, 184, 0, 0, 488, 292, 292, 164, 504, 256, 0, 508, 4, 4, 0, 508,
    4, 4, 4, 508, 0, 0, 248, 292, 292, 292, 184, 0, 0, 508, 260, 260, 260, 511, 0, 0, 256, 0, 0, 0,
    0, 0, 508, 1539, 1024, 0,
];
const CATEGORY_USE: &[u16] = &[
    255, 384, 256, 256, 256, 384, 255, 0, 128, 412, 292, 292, 292, 492, 0, 0, 248, 292, 292, 292,
    184, 0, 0, 1539, 508,
];
const CATEGORY_ETC: &[u16] = &[
    511, 273, 273, 273, 273, 273, 0, 4, 511, 260, 0, 248, 260, 260, 396, 136, 0, 1539, 508,
];

const CATEGORY_EQUIP: &[u16] = &[
    511, 273, 273, 273, 273, 273, 0, 0, 508, 260, 260, 260, 2044, 0, 0, 508, 256, 256, 256, 508, 0,
    0, 509, 0, 0, 2044, 260, 260, 260, 508, 0, 0, 1539, 508,
];

const ONE: &[u16] = &[0, 258, 257, 511, 256, 256, 0];

const DIGITS: [&[u16]; 10] = [
    &[16, 254, 257, 257, 257, 254, 16],
    ONE,
    &[0, 386, 321, 289, 273, 270, 0],
    &[0, 130, 257, 273, 273, 238, 0],
    &[64, 112, 72, 70, 511, 64, 64],
    &[0, 415, 265, 265, 265, 241, 0],
    &[0, 254, 265, 265, 265, 242, 0],
    &[0, 1, 385, 113, 13, 3, 0],
    &[0, 238, 273, 273, 273, 238, 0],
    &[0, 158, 289, 289, 289, 254, 0],
];

fn digit(strokes: &[u16]) -> Option<char> {
    DIGITS
        .iter()
        .position(|cell| *cell == strokes)
        .map(|index| (b'0' + index as u8) as char)
}

pub(super) fn name_digit(ink: &[u16]) -> Option<(char, usize)> {
    if let Some(value) = ink.get(..7).and_then(digit) {
        return Some((value, 7));
    }
    let mut cell = [0; 7];
    cell[1..6].copy_from_slice(ink.get(..5)?);
    Some((digit(&cell)?, 5))
}

pub(super) fn numeric(columns: &[u16]) -> Option<Message> {
    let (label, rest) = if let Some(rest) = columns.strip_prefix(YOU) {
        if let Some(val) = rest.strip_prefix(HAVE_GAINED_MESOS) {
            ("You have gained mesos", val)
        } else {
            ("You received EXP", rest.strip_prefix(RECEIVED_EXP)?)
        }
    } else {
        (
            "Bonus EXP for PARTY",
            columns.strip_prefix(BONUS_EXP_FOR_PARTY)?,
        )
    };
    let value = rest.strip_prefix(OPEN_PLUS)?.strip_suffix(CLOSE)?;
    if !value.len().is_multiple_of(7) {
        return None;
    }
    let digits = value
        .chunks_exact(7)
        .map(digit)
        .collect::<Option<String>>()?;
    message(&format!("{label} (+{digits})"))
}

/// A known ungrouped numeric lane with a missing digit must not go back
/// through whole-line OCR. It can turn a damaged "(+63)" into "(+6)".
pub(super) enum Number {
    Read(Message),
    Incomplete,
    Other,
}

/// Native letters are fixed across all values. A few missing or stray
/// foreground pixels in the words are acceptable only at full phrase width.
/// The sign, every digit cell and the ending stay exact.
pub(super) fn read_number(columns: &[u16]) -> Number {
    if let Some(value) = numeric(columns) {
        return Number::Read(value);
    }
    for (words, label) in [
        ([YOU, HAVE_GAINED_MESOS], "You have gained mesos"),
        ([YOU, RECEIVED_EXP], "You received EXP"),
        ([&[][..], BONUS_EXP_FOR_PARTY], "Bonus EXP for PARTY"),
    ] {
        let width = words[0].len() + words[1].len();
        let Some(rest) = columns.get(width..) else {
            continue;
        };
        let Some(digits) = rest.len().checked_sub(OPEN_PLUS.len() + CLOSE.len()) else {
            continue;
        };
        // Other sizes, group separators and different fonts keep their
        // ordinary whole-line recognizer.
        if digits == 0 || !digits.is_multiple_of(7) || digits > 70 {
            continue;
        }
        let mut differences = 0;
        for (seen, expected) in columns.iter().zip(words.into_iter().flatten()) {
            differences += (seen ^ expected).count_ones();
            if differences > 32 {
                break;
            }
        }
        if differences > 32 {
            continue;
        }
        if differences <= 6
            && let Some(cells) = rest
                .strip_prefix(OPEN_PLUS)
                .and_then(|v| v.strip_suffix(CLOSE))
            && let Some(digits) = cells.chunks_exact(7).map(digit).collect::<Option<String>>()
            && let Some(value) = message(&format!("{label} (+{digits})"))
        {
            return Number::Read(value);
        }
        return Number::Incomplete;
    }
    Number::Other
}

/// A complete category and multiplier anchor the quantity field even on
/// an unfamiliar item. The item name still has to be read independently.
pub(super) fn item_units(columns: &[u16]) -> Option<(&'static str, Option<u32>, &[u16])> {
    let (category, body) = if let Some(body) = columns.strip_suffix(CATEGORY_USE) {
        ("use", body)
    } else if let Some(body) = columns.strip_suffix(CATEGORY_EQUIP) {
        ("equip", body)
    } else {
        ("etc", columns.strip_suffix(CATEGORY_ETC)?)
    };
    let label = body.strip_suffix(EARNED)?;
    for n in 1..=10 {
        let end = label.len().checked_sub(7 * n)?;
        if label[..end].ends_with(MULTIPLIER) && end > MULTIPLIER.len() + 1 {
            let quantity = label[end..]
                .chunks_exact(7)
                .map(digit)
                .collect::<Option<String>>()
                .and_then(|digits| super::amount(&digits));
            return Some((category, quantity, &label[..end - MULTIPLIER.len()]));
        }
    }
    None
}

// When general OCR returns "xl" or "?l", inspect the actual glyphs. Require
// every pixel of " x1 earned. (Category)" including the printed digit, on
// the very same patch. An alphabetic l, partial tail or x11 cannot match.
pub(super) fn single_unit(image: &GrayImage, category: &str) -> bool {
    if image.height() != 11 {
        return false;
    }
    let category = match category {
        "etc" => CATEGORY_ETC,
        "use" => CATEGORY_USE,
        "equip" => CATEGORY_EQUIP,
        _ => return false,
    };
    let mut x = image.width();
    for part in [category, EARNED, ONE, MULTIPLIER] {
        for &expected in part.iter().rev() {
            if x == 0 {
                return false;
            }
            x -= 1;
            let mut col = 0;
            for y in 0..11 {
                if image.get_pixel(x, y)[0] == 0 {
                    col |= 1 << y;
                }
            }
            if col != expected {
                return false;
            }
        }
    }
    x >= 2
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::pickups::PickupLogReader;
    use image::{Rgba, RgbaImage};
    use minerva_core::Frame;

    const SIX: &[u16] = &[0, 254, 265, 265, 265, 242, 0];
    const SEVEN: &[u16] = &[0, 1, 385, 113, 13, 3, 0];
    const THREE: &[u16] = &[0, 130, 257, 273, 273, 238, 0];

    #[test]
    fn exact_numeric_line_requires_all_letters_digits_and_delimiters() {
        let row = [YOU, HAVE_GAINED_MESOS, OPEN_PLUS, SEVEN, SIX, CLOSE].concat();
        assert_eq!(numeric(&row).unwrap().mesos, Some(76));
        for i in 0..row.len() {
            let mut damaged = row.clone();
            damaged[i] ^= 1 << 10;
            assert!(numeric(&damaged).is_none());
        }
        assert!(numeric(&[&[100, 0][..], &row].concat()).is_none());
        assert!(numeric(&row[1..]).is_none());
        let exp = [YOU, RECEIVED_EXP, OPEN_PLUS, THREE, CLOSE].concat();
        assert_eq!(numeric(&exp).unwrap().kind, "exp");
        let party = [BONUS_EXP_FOR_PARTY, OPEN_PLUS, THREE, CLOSE].concat();
        assert_eq!(numeric(&party).unwrap().kind, "party_exp");
    }

    fn stamp(frame: &mut RgbaImage, row: &[u16], right: u32, top: u32, color: [u8; 3]) {
        for shadow in [1, 0] {
            let pixel = if shadow == 1 {
                Rgba([8, 10, 5, 255])
            } else {
                Rgba([color[0], color[1], color[2], 255])
            };
            for (col, &bits) in row.iter().enumerate() {
                for dy in 0..11 {
                    if bits & (1 << dy) != 0 {
                        frame.put_pixel(
                            right - row.len() as u32 + col as u32 + shadow,
                            top + dy + shadow,
                            pixel,
                        );
                    }
                }
            }
        }
    }

    const EIGHT: &[u16] = &[0, 238, 273, 273, 273, 238, 0];

    #[test]
    fn only_the_fixed_words_tolerate_sparse_ink_noise() {
        for (words, expected) in [
            ([YOU, HAVE_GAINED_MESOS].concat(), "mesos:63"),
            ([YOU, RECEIVED_EXP].concat(), "exp:63"),
            (BONUS_EXP_FOR_PARTY.to_vec(), "party_exp:63"),
        ] {
            let mut row = [words.as_slice(), OPEN_PLUS, SIX, THREE, CLOSE].concat();
            // Three missing strokes and three stray pixels in the words.
            for col in [0, 1, 2] {
                row[col] &= row[col] - 1;
                row[col] |= 1 << 10;
            }
            let Number::Read(value) = read_number(&row) else {
                panic!("fixed words should tolerate six damaged pixels")
            };
            assert_eq!(value.key, expected);
            for col in words.len()..row.len() {
                let mut damaged = row.clone();
                damaged[col] ^= 1 << 10;
                assert!(matches!(read_number(&damaged), Number::Incomplete));
            }
            row[3] ^= 1 << 10;
            assert!(matches!(read_number(&row), Number::Incomplete));
        }
        assert!(matches!(read_number(&[0; 163]), Number::Other));
    }

    const RIGHT: u32 = 253;
    const TOP: u32 = 50;

    fn notice(row: &[u16], ink: [u8; 3]) -> RgbaImage {
        let mut image = RgbaImage::from_pixel(260, 90, Rgba([51, 68, 34, 255]));
        stamp(&mut image, row, RIGHT, TOP, ink);
        image
    }

    fn read_notice(image: RgbaImage, ocr: Option<&str>) -> serde_json::Value {
        let frame = Frame {
            width: image.width(),
            height: image.height(),
            rgba: image.into_raw(),
            at_ms: 1000,
        };
        PickupLogReader::default().read_with(&frame, |_, _, _| {
            Some(ocr.expect("native reading must decide this row").to_owned())
        })
    }

    fn assert_unknown(image: RgbaImage, ocr: Option<&str>) {
        let view = read_notice(image, ocr);
        assert_eq!(view["state"], "unreadable");
        let rows = view["lines"].as_array().unwrap();
        assert_eq!(rows.len(), 1);
        assert_eq!(rows[0]["kind"], "unknown");
        assert!(rows[0]["mesos"].is_null() && rows[0].get("item").is_none());
    }

    #[test]
    fn prior_strip_is_independently_decoded_and_never_reused_across_epochs() {
        use crate::pickups::retrospect::History;
        use serde_json::json;
        let row = [YOU, HAVE_GAINED_MESOS, OPEN_PLUS, SIX, THREE, CLOSE].concat();
        let old = notice(&row, [205; 3]);
        let rect = json!({"x":RIGHT-row.len() as u32,"y":TOP,"width":row.len(),"height":11});
        let candidate =
            json!({"lines":[{"kind":"unknown","rect":rect,"visualKey":"old","inkContrast":192}]});
        let mut history = History::default();
        for (variant, expected) in [
            ("correct", true),
            ("changed", false),
            ("late", false),
            ("early", false),
            ("clipped", false),
            ("other value", false),
        ] {
            history.clear();
            history.set_context(Some([1, 1, 1]));
            let mut image = old.clone();
            if variant == "clipped" {
                for x in RIGHT - 10..RIGHT - 3 {
                    for y in TOP..TOP + 12 {
                        image.put_pixel(x, y, Rgba([31, 12, 10, 255]));
                    }
                }
            }
            history.observe(&image, 1000, &[TOP], &mut candidate.clone());
            if variant == "changed" {
                history.set_context(Some([1, 2, 1]));
            }
            let key = if variant == "other value" {
                "mesos:83"
            } else {
                "mesos:63"
            };
            let mut current =
                json!({"lines":[{"kind":"meso","key":key,"rect":rect,"inkContrast":180}]});
            let at = match variant {
                "late" => 1260,
                "early" => 1020,
                _ => 1100,
            };
            history.observe(&old, at, &[], &mut current);
            assert_eq!(
                current["lines"][0]["priorRead"]["atMs"] == 1000,
                expected,
                "{variant}"
            );
        }
    }

    #[test]
    fn replicated_native_text_preserves_logical_and_screen_bounds() {
        let row = [YOU, HAVE_GAINED_MESOS, OPEN_PLUS, THREE, SIX, CLOSE].concat();
        let original = notice(&row, [245; 3]);
        for (step, dx, dy) in [(4, 0, 0), (4, 1, 1), (3, 0, 0), (3, 1, 2), (3, 2, 1)] {
            let image = RgbaImage::from_fn(260 * step / 2 + dx, 90 * step / 2 + dy, |x, y| {
                let horizontal = ((x.saturating_sub(dx) + 1) * 2 - 1) / step;
                let vertical = ((y.saturating_sub(dy) + 1) * 2 - 1) / step;
                *original.get_pixel(horizontal, vertical)
            });
            let view = read_notice(image, None);
            assert_eq!(view["lines"][0]["mesos"], 36);
            assert_eq!(view["lines"][0]["screenRect"]["y"], TOP * step / 2 + dy);
            assert_eq!(view["lines"][0]["rect"]["height"], 11);
        }
    }

    #[test]
    fn white_on_white_needs_the_complete_digit_shadows_and_ending() {
        for right in [212, 222, 253] {
            for (n, digit) in DIGITS.iter().enumerate() {
                let row = [YOU, HAVE_GAINED_MESOS, OPEN_PLUS, SEVEN, *digit, CLOSE].concat();
                let mut image = RgbaImage::from_pixel(260, 90, Rgba([255; 4]));
                stamp(&mut image, &row, right, TOP, [255; 3]);
                let view = read_notice(image, None);
                assert_eq!(view["lines"][0]["mesos"], 70 + n);
            }
        }
        let mut damaged = RgbaImage::from_pixel(260, 90, Rgba([255; 4]));
        let row = [YOU, HAVE_GAINED_MESOS, OPEN_PLUS, SIX, THREE, CLOSE].concat();
        stamp(&mut damaged, &row, RIGHT, TOP, [255; 3]);
        for dx in 3..10 {
            for dy in 1..=11 {
                damaged.put_pixel(RIGHT + 1 - dx, TOP + dy, Rgba([255; 4]));
            }
        }
        let view = read_notice(damaged, Some("unrelated text"));
        assert!(
            view["lines"]
                .as_array()
                .unwrap()
                .iter()
                .all(|r| r["mesos"].is_null())
        );
    }

    #[test]
    fn white_item_over_snow_needs_a_literal_name_quantity_and_category() {
        let ore = &[
            254, 387, 257, 257, 257, 387, 254, 0, 0, 508, 4, 4, 0, 248, 292, 292, 292, 184, 0,
        ][..];
        let row = [ore, MULTIPLIER, THREE, EARNED, CATEGORY_ETC].concat();
        let mut image = RgbaImage::from_pixel(260, 90, Rgba([255; 4]));
        stamp(&mut image, &row, 222, TOP, [255; 3]);
        let view = read_notice(image, None);
        assert_eq!(view["lines"][0]["key"], "item:etc:ore:3");
    }

    #[test]
    fn uneven_fade_recovers_the_actual_last_digit_without_imputing_strokes() {
        let row = [YOU, HAVE_GAINED_MESOS, OPEN_PLUS, THREE, SIX, CLOSE].concat();
        let mut image = notice(&row, [145, 145, 135]);
        // Bright scenery behind just the right stem of the 6. These four
        // pixels lie outside the ordinary tolerance of the closing stroke.
        for y in 4..8 {
            image.put_pixel(RIGHT - 5, TOP + y, Rgba([225, 225, 145, 255]));
        }
        let view = read_notice(image, None);
        assert_eq!(view["lines"][0]["mesos"], 36);
    }

    #[test]
    fn broken_or_missing_last_digit_cannot_shorten_currency_or_item_quantity() {
        for (prefix, suffix) in [
            ([YOU, HAVE_GAINED_MESOS, OPEN_PLUS].concat(), CLOSE.to_vec()),
            ([YOU, MULTIPLIER].concat(), [EARNED, CATEGORY_USE].concat()),
        ] {
            for missing in [false, true] {
                let mut digit = THREE.to_vec();
                if missing {
                    digit.fill(0);
                } else {
                    digit[1] &= !2;
                }
                let row = [prefix.as_slice(), SIX, &digit, &suffix].concat();
                assert_unknown(notice(&row, [241; 3]), None);
            }
        }
    }

    #[test]
    fn independent_masks_with_different_valid_digits_are_ambiguous() {
        // The ordinary mask sees a 3 and the opacity mask sees an 8.
        // Both otherwise form complete receipts. Neither may win by order.
        for (prefix, suffix) in [
            ([YOU, HAVE_GAINED_MESOS, OPEN_PLUS].concat(), CLOSE.to_vec()),
            ([YOU, MULTIPLIER].concat(), [EARNED, CATEGORY_ETC].concat()),
        ] {
            let row = [prefix.as_slice(), SIX, THREE, &suffix].concat();
            let mut image = notice(&row, [145, 145, 135]);
            let left = RIGHT - (suffix.len() + THREE.len()) as u32;
            for (x, (&a, &b)) in THREE.iter().zip(EIGHT).enumerate() {
                for y in 0..11 {
                    if (a ^ b) & (1 << y) != 0 {
                        let only_three = a & (1 << y) != 0;
                        let color = if only_three {
                            [119, 119, 119, 255]
                        } else {
                            [225, 225, 145, 255]
                        };
                        image.put_pixel(left + x as u32, TOP + y, Rgba(color));
                    }
                }
            }
            assert_unknown(image, None);
        }
    }

    #[test]
    fn native_equipment_name_and_unit_can_skip_inference() {
        let ore = &[
            254, 387, 257, 257, 257, 387, 254, 0, 0, 508, 4, 4, 0, 248, 292, 292, 292, 184, 0,
        ];
        let row = [&ore[..], MULTIPLIER, ONE, EARNED, CATEGORY_EQUIP].concat();
        let result = read_notice(notice(&row, [241; 3]), None);
        assert_eq!(result["lines"][0]["key"], "item:equip:ore:1");
    }

    #[test]
    fn visible_item_units_and_category_must_agree_with_ocr() {
        let row = [YOU, MULTIPLIER, SIX, THREE, EARNED, CATEGORY_USE].concat();
        assert_eq!(item_units(&row), Some(("use", Some(63), YOU)));
        let image = notice(&row, [241; 3]);
        let view = read_notice(image.clone(), Some("Arrows x63 earned. (Use)"));
        assert_eq!(view["lines"][0]["item"]["quantity"], 63);
        for contradictory in [
            "Arrows x6 earned. (Use)",
            "Arrows x63 earned. (Etc)",
            "You have gained mesos (+63)",
        ] {
            assert_unknown(image.clone(), Some(contradictory));
        }
    }

    #[test]
    fn aligned_party_and_equal_meso_receipts_survive_moving_terrain_without_inference() {
        let mut reader = PickupLogReader::default();
        let meso = [YOU, HAVE_GAINED_MESOS, OPEN_PLUS, SIX, THREE, CLOSE].concat();
        let party = [BONUS_EXP_FOR_PARTY, OPEN_PLUS, THREE, CLOSE].concat();
        let mut last = None;
        for (at, inset, light) in [(1000, 7, 244), (1150, 24, 207)] {
            let mut image = RgbaImage::from_fn(640, 255, |x, y| {
                let pixel = (((x + at) * y * 11) % 107) as u8;
                Rgba([pixel, pixel + 44, pixel / 2, 255])
            });
            let right = 640 - inset;
            stamp(&mut image, &party, right, 114, [light, light, 34]);
            for y in [128, 142] {
                stamp(&mut image, &meso, right, y, [light, light, light]);
            }
            let frame = Frame {
                width: 640,
                height: 255,
                rgba: image.into_raw(),
                at_ms: at.into(),
            };
            let view = reader.read_with(&frame, |_, _, _| {
                panic!("exact rows should avoid model work")
            });
            assert_eq!(view["partial"], false);
            let lines = view["lines"].as_array().unwrap();
            assert_eq!(lines.len(), 3);
            assert_eq!(lines[0]["kind"], "party_exp");
            assert_eq!(lines[1]["mesos"], 63);
            assert_eq!(lines[2]["mesos"], 63);
            assert_eq!(lines[1]["visualKey"], lines[2]["visualKey"]);
            assert_eq!(lines[1]["inkContrast"], light - 10);
            if let Some(previous) = last {
                assert_eq!(lines[1]["visualKey"], previous);
            }
            last = Some(lines[1]["visualKey"].clone());
        }
    }

    #[test]
    fn multiplier_needs_an_exact_digit_marker_and_matching_category() {
        for (category, tail) in [("use", CATEGORY_USE), ("etc", CATEGORY_ETC)] {
            let crop = |digits: &[u16]| {
                let bits = [YOU, MULTIPLIER, digits, EARNED, tail].concat();
                GrayImage::from_fn(bits.len() as u32, 11, |x, y| {
                    image::Luma([if bits[x as usize] & (1 << y) != 0 {
                        0
                    } else {
                        255
                    }])
                })
            };
            let good = crop(ONE);
            assert!(single_unit(&good, category));
            assert!(!single_unit(&good, "equip"));
            assert!(!single_unit(
                &good,
                if category == "use" { "etc" } else { "use" }
            ));
            assert!(!single_unit(&crop(&[ONE, ONE].concat()), category));
            assert!(!single_unit(&crop(&[0, 0, 0, 511, 0, 0, 0]), category));
        }
    }
}
