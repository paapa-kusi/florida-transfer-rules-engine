"""Synthetic-text tests for the SCNS descriptor audit record rules.

Run: python3 -B -m unittest research/scns_descriptor_audit/test_records.py
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import records as R  # noqa: E402


def row(**overrides):
    base = {"prefix": "XYZ", "number": "1234", "suffix": "", "title": "Sample Course",
            "unit_kind": "credits", "non_transfer": False,
            "description": "Students study eight or more words of course content here."}
    base.update(overrides)
    return base


class IdentityKey(unittest.TestCase):
    def test_level_digit_is_ignored_and_lab_code_kept(self):
        self.assertEqual(R.identity_key("CGS", "1100", ""), R.identity_key("CGS", "2100", ""))
        self.assertNotEqual(R.identity_key("CHM", "2045", "L"), R.identity_key("CHM", "2045", ""))
        self.assertEqual(R.identity_key("BSC", "2010", "C"), ("BSC", "010", "C"))

    def test_honors_suffix_is_not_a_lab_code(self):
        self.assertEqual(R.identity_key("ACG", "2021", "H"), ("ACG", "021", ""))


class Exclusions(unittest.TestCase):
    def test_preregistered_exclusions(self):
        cases = {
            "training_prefix": row(prefix="ENC"),
            "pilot_prefix": row(prefix="POS"),
            "career_or_developmental": row(number="0418"),
            "x900_series": row(number="2930"),
            "non_transfer_flag": row(non_transfer=True),
            "non_credit_units": row(unit_kind="hours"),
            "honors_variant": row(suffix="H"),
            "applied_performing_arts": row(prefix="MVK"),
            "criminal_justice_academy": row(prefix="CJK"),
            "exception_title": row(title="Clinical Practice I"),
            "cross_reference": row(description="The same course description as XYZ 1234 with honors content added."),
            "short_description": row(description="Too short."),
        }
        for reason, record in cases.items():
            with self.subTest(reason=reason):
                self.assertEqual(R.exclusion_reason(record), reason)
        self.assertEqual(R.exclusion_reason(row(prefix="TPP", number="2300")), None)
        self.assertEqual(R.exclusion_reason(row(prefix="TPP", number="2100")), "applied_performing_arts")
        self.assertIsNone(R.exclusion_reason(row()))


class Masking(unittest.TestCase):
    def test_banner_and_hyphenated_course_codes(self):
        text = R.clean_body("IRSC", "MUT- MUSIC THEORY\nStudy scoring with MUT–2117 and mut-2118.")
        self.assertEqual(R.mask_codes(text), "Study scoring with [COURSE] and [COURSE].")

    def test_clinic_and_zero_credit_exclusions(self):
        self.assertEqual(R.exclusion_reason(row(title="Radiography Clinic I")), "exception_title")
        self.assertEqual(R.exclusion_reason(row(units="0.0")), "non_credit_units")
        self.assertIsNone(R.exclusion_reason(row(units="0–3")))

    def test_exact_tie_has_no_chosen_index(self):
        self.assertIsNone(R.unique_top_index([0.4, 0.8, 0.8]))
        self.assertEqual(R.unique_top_index([0.4, 0.8, 0.5]), 1)

    def test_codes_never_reach_model_text(self):
        text = R.model_text(row(description="Prerequisite: XYZ 1233 or XYZ1232L or XYZ 20935l. Covers many topics in depth today."))
        self.assertNotRegex(text, r"[A-Z]{3} ?\d{4}")
        self.assertEqual(text.count("[COURSE]"), 3)


class Headings(unittest.TestCase):
    def test_prerequisite_code_line_is_not_a_heading(self):
        text = "Co-requisites: ABC 2639L, \nABC 2661 \nABC 1741 \nVeterinary Terms\n1 Credit \nBody text.\n"
        codes = [m["number"] for m in R.HEADING["HCC"].finditer(text)]
        self.assertEqual(codes, ["1741"])

    def test_irsc_title_with_parentheses_and_wrapped_units(self):
        text = "ABC 2120 - Security Fundamentals (Security+) (3 \ncredits) \nBody.\n"
        match = R.HEADING["IRSC"].search(text)
        self.assertEqual(match["title"].strip(), "Security Fundamentals (Security+)")
        self.assertEqual(match["unit_kind"], "credits")


if __name__ == "__main__":
    unittest.main()
