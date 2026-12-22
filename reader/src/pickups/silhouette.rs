//! Read the actual offset shadows where white ink blends into white scenery.
//! Each glyph contributes shadow pixels except where the following column
//! covers them diagonally. Demand every terminal shadow and every bright
//! foreground point. Never send an inferred mask to general OCR.
use super::*;
use crate::pickups::item_letters;

#[derive(Clone, Copy)]
struct Lane<'a> {
    light: &'a [u16],
    shadow: &'a [u16],
    next: u16,
}

impl<'a> Lane<'a> {
    fn strip(self, glyph: &[u16]) -> Option<Self> {
        let n = self.light.len().checked_sub(glyph.len())?;
        let mut next = self.next;
        for (i, &ink) in glyph.iter().enumerate().rev() {
            if self.light[n + i] & ink != ink || self.shadow[n + i] != ink & !(next >> 1) {
                return None;
            }
            next = ink;
        }
        Some(Self {
            light: &self.light[..n],
            shadow: &self.shadow[..n],
            next,
        })
    }

    fn numbers(self) -> Option<(Self, Vec<u16>)> {
        let mut lane = self;
        let mut strokes = Vec::new();
        for _ in 0..10 {
            let mut choices = DIGITS
                .iter()
                .filter_map(|g| lane.strip(g).map(|prev| (prev, g)));
            let Some((before, cell)) = choices.next() else {
                break;
            };
            if choices.next().is_some() {
                return None;
            }
            strokes.extend(cell.iter().rev());
            lane = before;
        }
        strokes.reverse();
        (!strokes.is_empty()).then_some((lane, strokes))
    }

    fn name(self, category: &str, quantity: u32) -> Option<Vec<u16>> {
        // Match whole letters backwards, including their spacing. More than
        // one valid spelling, or excessive branching, leaves the name unknown.
        let mut todo = vec![(self, Vec::new())];
        let mut result = None;
        for _ in 0..512 {
            let Some((lane, mut reversed)) = todo.pop() else {
                return result;
            };
            if lane.shadow.iter().all(|&v| v == 0) {
                reversed.reverse();
                if item_letters::decode(&reversed, category, quantity).is_some() {
                    if result.is_some() {
                        return None;
                    }
                    result = Some(reversed);
                }
                continue;
            }
            for shape in item_letters::LETTERS
                .iter()
                .map(|(_, g)| *g)
                .chain(std::iter::once(&[0u16][..]))
            {
                // A lone stem or punctuation mark must be isolated on
                // both sides. Without this test a diagonal overlap can
                // masquerade as an extra apostrophe.
                if shape.len() == 1
                    && shape[0] != 0
                    && (lane.next != 0 || lane.shadow.iter().rev().nth(1).is_some_and(|&v| v != 0))
                {
                    continue;
                }
                if let Some(left) = lane.strip(shape) {
                    if todo.len() >= 32 {
                        return None;
                    }
                    let mut candidate = reversed.clone();
                    candidate.extend(shape.iter().rev());
                    todo.push((left, candidate));
                }
            }
        }
        None
    }
}

pub(in crate::pickups) fn read(light: &[u16], shadow: &[u16]) -> Option<Vec<u16>> {
    if light.len() != shadow.len() || !(80..=615).contains(&shadow.len()) {
        return None;
    }
    let lane = Lane {
        light,
        shadow,
        next: 0,
    };
    if let Some((prefix, digits)) = lane.strip(CLOSE).and_then(Lane::numbers) {
        let words = prefix.strip(OPEN_PLUS)?;
        for parts in [
            [YOU, HAVE_GAINED_MESOS],
            [YOU, RECEIVED_EXP],
            [&[][..], BONUS_EXP_FOR_PARTY],
        ] {
            if let Some(rest) = words.strip(parts[1]).and_then(|l| l.strip(parts[0]))
                && rest.shadow.iter().all(|&b| b == 0)
            {
                let full = [parts[0], parts[1], OPEN_PLUS, &digits, CLOSE].concat();
                numeric(&full)?;
                return Some(full);
            }
        }
        return None;
    }
    for (label, ending) in [
        ("etc", CATEGORY_ETC),
        ("use", CATEGORY_USE),
        ("equip", CATEGORY_EQUIP),
    ] {
        if let Some((prefix, digits)) = lane
            .strip(ending)
            .and_then(|l| l.strip(EARNED))
            .and_then(Lane::numbers)
        {
            let number = digits
                .chunks_exact(7)
                .map(digit)
                .collect::<Option<String>>()?;
            let name = prefix
                .strip(MULTIPLIER)?
                .name(label, super::super::amount(&number)?)?;
            let full = [name.as_slice(), MULTIPLIER, &digits, EARNED, ending].concat();
            let (category, quantity, word) = item_units(&full)?;
            item_letters::decode(word, category, quantity?)?;
            return Some(full);
        }
    }
    None
}
