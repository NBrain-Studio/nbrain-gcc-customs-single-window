import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nbrain_gcc_customs import (
    calculate_landed_import_taxes,
    iso6346_check_digit,
    validate_egypt_nafeza_acid,
    verify_iso6346_container,
)

class TestCustoms(unittest.TestCase):
    def test_iso6346_standard_vector(self):
        self.assertEqual(iso6346_check_digit("CSQU305438"), "3")
        self.assertTrue(verify_iso6346_container("CSQU-305438-3"))
        self.assertFalse(verify_iso6346_container("CSQU-305438-9"))

    def test_saudi_fasah_saber_and_cascading_vat(self):
        res = calculate_landed_import_taxes("100000.00", "8504.40.00", "SA", duty_rate_bps=500, excise_rate_bps=0, has_saber_pcoc=True, has_saber_scoc=False)
        self.assertEqual(res["customs_duty"], "5000.00")
        self.assertEqual(res["vat_taxable_base"], "105000.00")
        self.assertEqual(res["import_vat"], "15750.00")
        self.assertFalse(res["fasah_clearance_ready"])
        self.assertEqual(res["holds"], ["MISSING_SABER_SCOC"])

    def test_sweetened_beverage_excise_cascade(self):
        res = calculate_landed_import_taxes("100000.00", "2202.10", "SA", duty_rate_bps=500, excise_rate_bps=5000)
        self.assertEqual(res["excise_tax"], "52500.00")
        self.assertEqual(res["import_vat"], "23625.00")
        self.assertEqual(res["total_landed_cost"], "181125.00")

    def test_egypt_nafeza_acid(self):
        ok = validate_egypt_nafeza_acid("2026120600123456789", "100-200-300", "CX-99881", "2026-12-01", "2026-12-05")
        self.assertTrue(ok["valid"])
        late = validate_egypt_nafeza_acid("2026120600123456789", "100200300", "CX-99881", "2026-12-06", "2026-12-05")
        self.assertFalse(late["valid"])

if __name__ == "__main__":
    unittest.main()
