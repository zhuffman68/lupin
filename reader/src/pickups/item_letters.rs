//! Native receipt typeface, in the same column format as lettering.rs.
//! Only decode complete supported names. Never match a partial word, invent
//! missing strokes or use a previously observed name for another quantity.
use super::{Message, message};

pub(super) const LETTERS: &[(char, &[u16])] = &[
    ('A', &[384, 240, 46, 33, 46, 240, 384]),
    ('B', &[511, 273, 273, 273, 283, 238]),
    ('C', &[126, 130, 257, 257, 257, 257, 130]),
    ('D', &[511, 257, 257, 257, 257, 130, 126]),
    ('E', &[511, 273, 273, 273, 273, 273]),
    ('F', &[511, 17, 17, 17, 17, 1]),
    ('G', &[254, 131, 257, 257, 273, 403, 242]),
    ('H', &[511, 16, 16, 16, 16, 16, 511]),
    ('J', &[128, 384, 257, 257, 255]),
    ('K', &[511, 16, 24, 36, 194, 385]),
    ('L', &[511, 256, 256, 256, 256, 256]),
    ('M', &[511, 15, 112, 384, 112, 14, 511]),
    ('N', &[511, 3, 12, 16, 96, 384, 511]),
    ('O', &[254, 387, 257, 257, 257, 387, 254]),
    ('P', &[511, 33, 33, 33, 33, 30]),
    ('R', &[511, 17, 17, 17, 49, 209, 398]),
    ('S', &[142, 265, 265, 273, 273, 242]),
    ('T', &[1, 1, 1, 511, 1, 1, 1]),
    ('U', &[255, 384, 256, 256, 256, 384, 255]),
    ('V', &[1, 30, 240, 256, 240, 30, 1]),
    ('W', &[3, 62, 480, 448, 60, 3, 60, 448, 480, 62, 3]),
    ('X', &[387, 108, 24, 108, 387]),
    ('Y', &[3, 12, 496, 12, 3]),
    ('Z', &[257, 449, 353, 281, 269, 259, 256]),
    ('a', &[488, 292, 292, 164, 504, 256]),
    ('b', &[511, 260, 260, 260, 508]),
    ('c', &[248, 260, 260, 396, 136]),
    ('d', &[508, 260, 260, 260, 511]),
    ('e', &[248, 292, 292, 292, 184]),
    ('f', &[4, 511, 5]),
    ('g', &[1532, 1284, 1284, 1164, 1020]),
    ('h', &[511, 4, 4, 4, 508]),
    ('i', &[509]),
    ('k', &[511, 32, 120, 396, 256]),
    ('l', &[511]),
    ('m', &[508, 8, 4, 4, 508, 8, 4, 4, 508]),
    ('n', &[508, 4, 4, 4, 508]),
    ('o', &[248, 260, 260, 260, 248]),
    ('p', &[2044, 260, 260, 260, 508]),
    ('q', &[508, 260, 260, 260, 2044]),
    ('r', &[508, 4, 4]),
    ('s', &[128, 412, 292, 292, 292, 492]),
    ('t', &[4, 511, 260]),
    ('u', &[508, 256, 256, 256, 508]),
    ('v', &[12, 240, 256, 240, 12]),
    ('w', &[12, 240, 256, 248, 4, 248, 256, 240, 12]),
    ('x', &[260, 220, 32, 476, 260]),
    ('y', &[1036, 1144, 896, 112, 12]),
    ('z', &[256, 452, 308, 284, 256]),
    ('&', &[64, 432, 286, 313, 329, 198, 304, 256]),
    (',', &[1792]),
    ('+', &[16, 16, 124, 16, 16]),
    ('(', &[508, 1539, 1024]),
    (')', &[1539, 508]),
    ('-', &[32, 32]),
    (':', &[260]),
    ('/', &[384, 124, 3]),
    ('\'', &[7]),
    ('.', &[256]),
];

pub(super) fn decode(mut ink: &[u16], category: &str, quantity: u32) -> Option<Message> {
    let mut name = String::new();
    while !ink.is_empty() {
        let gap = ink.iter().take_while(|&&bits| bits == 0).count();
        ink = &ink[gap..];
        if ink.is_empty() {
            if gap > 2 {
                return None;
            }
            break;
        }
        match gap {
            0..=2 => (),
            4..=6 => name.push(' '),
            _ => return None,
        }
        // The digit cells include a varying amount of leading and trailing
        // blank space. Preserve the exact nonblank strokes inside item names.
        if !name.is_empty() {
            if let Some((digit, len)) = super::lettering::name_digit(ink) {
                name.push(digit);
                ink = &ink[len..];
                continue;
            }
        }
        let &(letter, columns) = LETTERS
            .iter()
            .filter(|(_, shape)| ink.starts_with(shape))
            .max_by_key(|(_, shape)| shape.len())?;
        // The single vertical stroke is shared by uppercase I and
        // lowercase l. Only an initial capital is legal in this decoder.
        let letter = if name.is_empty() && letter == 'l' {
            'I'
        } else {
            letter
        };
        if name.is_empty() && !letter.is_ascii_uppercase() {
            return None;
        }
        ink = &ink[columns.len()..];
        // Single stems must be isolated from adjoining strokes.
        if columns.len() == 1
            && letter != '\''
            && ((!name.is_empty() && gap == 0) || ink.first().is_some_and(|&v| v != 0))
        {
            return None;
        }
        name.push(letter);
    }
    if name.len() < 3 || name.ends_with(' ') || name.contains("....") {
        return None;
    }
    message(&format!("{name} x{quantity} earned. ({category})"))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn new_initial_strokes_and_punctuation_preserve_the_receipt_name() {
        for name in ["Ice", "Violet", "Ore & Ore", "Violet, Ore"] {
            let mut row = Vec::new();
            for ch in name.chars() {
                if !row.is_empty() {
                    row.push(0);
                }
                if ch == ' ' {
                    row.extend([0; 3]);
                    continue;
                }
                let glyph = if ch == 'I' { 'l' } else { ch };
                row.extend_from_slice(LETTERS.iter().find(|(c, _)| *c == glyph).unwrap().1);
            }
            assert_eq!(decode(&row, "etc", 1).unwrap().item.unwrap().name, name);
        }
    }

    #[test]
    fn punctuation_and_item_digits_need_all_their_strokes() {
        let mut columns = Vec::new();
        for ch in "Fireman's Axe-".chars() {
            if ch == ' ' {
                columns.extend([0; 3]);
                continue;
            }
            if !columns.is_empty() {
                columns.push(0);
            }
            columns.extend_from_slice(LETTERS.iter().find(|(c, _)| *c == ch).unwrap().1);
        }
        columns.extend([0, 386, 321, 289, 273, 270, 0]);
        assert_eq!(
            decode(&columns, "equip", 1).unwrap().key,
            "item:equip:fireman's axe-2:1"
        );
    }

    #[test]
    fn names_must_be_read_in_full_from_current_glyphs() {
        let mut ore = vec![
            254, 387, 257, 257, 257, 387, 254, 0, 0, 508, 4, 4, 0, 248, 292, 292, 292, 184, 0,
        ];
        let row = decode(&ore, "etc", 25).unwrap();
        assert_eq!(row.key, "item:etc:ore:25");
        ore[10] ^= 1;
        assert!(decode(&ore, "etc", 25).is_none());
        assert!(decode(&ore[3..], "etc", 25).is_none());
    }
}
