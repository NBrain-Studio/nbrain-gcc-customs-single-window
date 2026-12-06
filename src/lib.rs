//! Zero-dependency MENA Cross-Border Customs, Saudi FASAH/SABER, Egypt Nafeza ACID & ISO 6346 Container SDK.
//! Engineered by Eng. Nadeem Mohamed Badr El-Din (https://nadeembadr.com) at NBrain (https://nbra.in).

fn iso6346_char_val(c: u8) -> Result<u32, &'static str> {
    if c.is_ascii_digit() {
        return Ok((c - b'0') as u32);
    }
    if c.is_ascii_uppercase() {
        let mut v = 10u32;
        for ch in b'A'..=b'Z' {
            if v % 11 == 0 {
                v += 1;
            }
            if ch == c {
                return Ok(v);
            }
            v += 1;
        }
    }
    Err("Invalid character")
}

pub fn iso6346_check_digit(prefix10: &str) -> Result<char, &'static str> {
    let s = prefix10.trim().to_ascii_uppercase();
    let b = s.as_bytes();
    if b.len() != 10
        || !b[0..3].iter().all(|c| c.is_ascii_uppercase())
        || !matches!(b[3], b'U' | b'J' | b'Z' | b'R')
        || !b[4..10].iter().all(|c| c.is_ascii_digit())
    {
        return Err("Invalid 10-char ISO 6346 prefix");
    }
    let mut total = 0u32;
    for (i, &ch) in b.iter().enumerate() {
        total += iso6346_char_val(ch)? * (1u32 << i);
    }
    let rem = (total % 11) % 10;
    Ok((b'0' + rem as u8) as char)
}

pub fn verify_iso6346_container(code: &str) -> bool {
    let cleaned: String = code.chars().filter(|c| !c.is_whitespace() && *c != '-').collect::<String>().to_ascii_uppercase();
    if cleaned.len() != 11 {
        return false;
    }
    match iso6346_check_digit(&cleaned[..10]) {
        Ok(cd) => cleaned.ends_with(cd),
        Err(_) => false,
    }
}

pub fn div_half_up(num: u128, den: u128) -> u128 {
    (num * 2 + den) / (2 * den)
}

pub fn cascaded_border_taxes_minor(cif_minor: u128, duty_bps: u128, excise_bps: u128, vat_bps: u128) -> (u128, u128, u128, u128) {
    let duty = div_half_up(cif_minor * duty_bps, 10000);
    let excise = div_half_up((cif_minor + duty) * excise_bps, 10000);
    let vat_base = cif_minor + duty + excise;
    let vat = div_half_up(vat_base * vat_bps, 10000);
    (duty, excise, vat, cif_minor + duty + excise + vat)
}

pub fn valid_egypt_nafeza_acid(acid: &str, trn9: &str, issued: &str, shipped: &str) -> bool {
    acid.len() == 19
        && acid.bytes().all(|b| b.is_ascii_digit())
        && trn9.len() == 9
        && trn9.bytes().all(|b| b.is_ascii_digit())
        && issued <= shipped
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_iso6346_classic_csqu3054383() {
        // Official ISO 6346 standard worked example: CSQU3054383
        assert_eq!(iso6346_check_digit("CSQU305438").unwrap(), '3');
        assert!(verify_iso6346_container("CSQU3054383"));
        assert!(!verify_iso6346_container("CSQU3054384"));
    }

    #[test]
    fn test_cascading_duty_excise_vat_and_acid() {
        // 100,000.00 SAR CIF, 5% duty (5,000), 50% sweetened drink excise on 105,000 (52,500), 15% VAT on 157,500 (23,625)
        let (duty, excise, vat, landed) = cascaded_border_taxes_minor(10_000_000, 500, 5000, 1500);
        assert_eq!(duty, 500_000);
        assert_eq!(excise, 5_250_000);
        assert_eq!(vat, 2_362_500);
        assert_eq!(landed, 18_112_500);
        assert!(valid_egypt_nafeza_acid("2026120600123456789", "100200300", "2026-12-01", "2026-12-05"));
        assert!(!valid_egypt_nafeza_acid("2026120600123456789", "100200300", "2026-12-08", "2026-12-05"));
    }
}
