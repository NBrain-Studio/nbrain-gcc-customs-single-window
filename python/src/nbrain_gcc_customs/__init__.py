"""MENA Cross-Border Customs, Single Window & Maritime Container Compliance SDK.

Covers:
- ISO 6346 shipping container check-digit calculation & verification (owner + category U/J/Z + 6-digit serial + weighted 2^i mod 11).
- GCC 12-digit Integrated Tariff Harmonized System (HS) code normalization & Saudi SABER PCoC/SCoC conformity gate.
- Exact minor-unit CIF + Customs Duty + Selective Excise Tax + Cascading Import VAT landed-cost engine across SA, AE, BH, OM, EG.
- Egypt Nafeza 19-digit Advance Cargo Information Declaration (ACID) + 9-digit Egyptian Importer Tax ID + pre-loading timestamp gate.

Engineered by Eng. Nadeem Mohamed Badr El-Din (https://nadeembadr.com) at NBrain (https://nbra.in).
"""
from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal

__all__ = [
    "iso6346_check_digit",
    "verify_iso6346_container",
    "normalize_gcc_hs_code",
    "calculate_landed_import_taxes",
    "validate_egypt_nafeza_acid",
]

# ISO 6346 letter mapping (multiples of 11 skipped: A=10, B=12..K=21, L=23..U=32, V=34..Z=38)
_ISO6346_MAP = {}
_val = 10
for _ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    if _val % 11 == 0:
        _val += 1
    _ISO6346_MAP[_ch] = _val
    _val += 1

SABER_REGULATED_CHAPTERS = {"33", "34", "40", "68", "69", "70", "73", "84", "85", "87", "94", "95"}
VAT_CONFIG = {"SA": (1500, 2, "SAR"), "AE": (500, 2, "AED"), "EG": (1400, 2, "EGP"), "BH": (1000, 3, "BHD"), "OM": (500, 3, "OMR")}


def iso6346_check_digit(prefix10: str) -> str:
    """Computes the ISO 6346 check digit for a 10-character container prefix (e.g. 'MSCU663987' -> '1' or similar)."""
    s = str(prefix10).strip().upper()
    if len(s) != 10 or not s[:3].isalpha() or s[3] not in ("U", "J", "Z", "R") or not s[4:10].isdigit():
        raise ValueError(f"Invalid 10-char ISO 6346 prefix: {prefix10!r}")
    total = 0
    for i, ch in enumerate(s):
        v = _ISO6346_MAP[ch] if ch.isalpha() else int(ch)
        total += v * (1 << i)
    rem = (total % 11) % 10
    return str(rem)


def verify_iso6346_container(container_number: str) -> bool:
    s = re.sub(r"[\s\-]", "", str(container_number).upper())
    if len(s) != 11 or not s[10].isdigit():
        return False
    try:
        return iso6346_check_digit(s[:10]) == s[10]
    except ValueError:
        return False


def normalize_gcc_hs_code(hs_code: str) -> dict:
    digits = re.sub(r"[\s.]", "", str(hs_code))
    if len(digits) not in (6, 8, 10, 12) or not digits.isdigit():
        raise ValueError(f"HS code must be 6, 8, 10, or 12 digits: {hs_code!r}")
    hs12 = digits.ljust(12, "0")
    chapter = hs12[:2]
    return {
        "hs6_international": hs12[:6],
        "hs12_gcc": hs12,
        "formatted": f"{hs12[0:4]}.{hs12[4:6]}.{hs12[6:8]}.{hs12[8:12]}",
        "chapter": chapter,
        "saber_regulated": chapter in SABER_REGULATED_CHAPTERS,
    }


def _to_minor(amount, dec: int) -> int:
    d = Decimal(str(amount).strip())
    if d.is_nan() or d < 0:
        raise ValueError("Amount must be non-negative")
    q = d.quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)
    return int((q * (10 ** dec)).to_integral_value(rounding=ROUND_HALF_UP))


def _fmt_minor(m: int, dec: int) -> str:
    s = 10 ** dec
    return f"{m // s}.{m % s:0{dec}d}"


def _div_half_up(num: int, den: int) -> int:
    return (num * 2 + den) // (2 * den)


def calculate_landed_import_taxes(
    cif_local_currency,
    hs_code: str,
    country: str = "SA",
    duty_rate_bps: int = 500,
    excise_rate_bps: int = 0,
    has_saber_pcoc: bool = True,
    has_saber_scoc: bool = True,
) -> dict:
    """Computes cascading Customs Duty -> Selective Excise -> Import VAT on CIF + Duty + Excise."""
    cc = country.upper()
    vat_bps, dec, ccy = VAT_CONFIG[cc]
    hs = normalize_gcc_hs_code(hs_code)
    cif_m = _to_minor(cif_local_currency, dec)
    duty_m = _div_half_up(cif_m * duty_rate_bps, 10000)
    excise_base_m = cif_m + duty_m
    excise_m = _div_half_up(excise_base_m * excise_rate_bps, 10000)
    vat_base_m = cif_m + duty_m + excise_m
    vat_m = _div_half_up(vat_base_m * vat_bps, 10000)

    holds = []
    if cc == "SA" and hs["saber_regulated"]:
        if not has_saber_pcoc:
            holds.append("MISSING_SABER_PCOC")
        if not has_saber_scoc:
            holds.append("MISSING_SABER_SCOC")

    return {
        "country": cc,
        "currency": ccy,
        "hs12_gcc": hs["hs12_gcc"],
        "cif_value": _fmt_minor(cif_m, dec),
        "customs_duty": _fmt_minor(duty_m, dec),
        "excise_tax": _fmt_minor(excise_m, dec),
        "vat_taxable_base": _fmt_minor(vat_base_m, dec),
        "import_vat": _fmt_minor(vat_m, dec),
        "total_border_taxes": _fmt_minor(duty_m + excise_m + vat_m, dec),
        "total_landed_cost": _fmt_minor(cif_m + duty_m + excise_m + vat_m, dec),
        "fasah_clearance_ready": len(holds) == 0,
        "holds": holds,
    }


def validate_egypt_nafeza_acid(
    acid_number: str,
    egypt_importer_tax_id: str,
    cargox_exporter_id: str,
    acid_issued_date: str,
    cargo_shipped_date: str,
) -> dict:
    """Validates Egypt Nafeza 19-digit ACID pre-shipment compliance rules."""
    errors = []
    acid = re.sub(r"\s+", "", str(acid_number))
    trn = re.sub(r"[\s\-]", "", str(egypt_importer_tax_id))
    if not re.fullmatch(r"\d{19}", acid):
        errors.append("INVALID_19_DIGIT_ACID")
    if not re.fullmatch(r"\d{9}", trn):
        errors.append("INVALID_9_DIGIT_EGYPT_TAX_ID")
    if not str(cargox_exporter_id).strip():
        errors.append("MISSING_CARGOX_EXPORTER_ID")
    if str(acid_issued_date) > str(cargo_shipped_date):
        errors.append("ACID_ISSUED_AFTER_LOADING_REJECTED")
    return {"system": "EGYPT_NAFEZA_ACI", "valid": len(errors) == 0, "acid": acid, "errors": errors}
