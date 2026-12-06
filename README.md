# `nbrain-gcc-customs-single-window` — MENA Customs, Saudi FASAH/SABER, Egypt Nafeza ACID & ISO 6346 SDK

Engineered by **[Eng. Nadeem Mohamed Badr El-Din](https://nadeembadr.com)** ([ORCID `0009-0005-5836-2631`](https://orcid.org/0009-0005-5836-2631)) — Founder of **[NBrain (`nbra.in`)](https://nbra.in)**.

Zero-dependency cross-border trade, customs valuation, and maritime manifest compliance SDK in **Python and Rust**:

- **GCC 12-Digit Harmonized System (`HS`) & Cascading Landed Cost**: Computes exact integer minor-unit `CIF -> Customs Duty -> Selective Excise Tax (50%/100%) -> Import VAT on (CIF + Duty + Excise)` across `SAR`, `AED`, `EGP`, `BHD` (3-decimal), and `OMR` (3-decimal).
- **Saudi ZATCA FASAH & SABER Gate**: Flags regulated HS chapters (`84`, `85`, `87`, `95`, `33`, `69`, `73`, `94`) missing Product (`PCoC`) or Shipment (`SCoC`) Certificates of Conformity prior to port arrival.
- **Egypt Nafeza 19-Digit `ACID` Pre-Shipment Gate**: Verifies 19-digit Advance Cargo Information Declarations, 9-digit Egyptian Importer Tax IDs, CargoX exporter IDs, and pre-loading issuance timestamps.
- **ISO 6346 Maritime Container Verifier**: Exact weighted `2^i mod 11` check-digit calculator verified against official ISO `CSQU3054383` vectors.

License: MIT
