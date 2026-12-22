from __future__ import annotations

import unittest

from redaksi import fields as F
from redaksi.redact import resolve_selection


class TestFields(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(F.normalize("  Tempat/Tgl  Lahir : "), "tempat/tgl lahir")
        self.assertEqual(F.normalize("Gol. Darah"), "gol. darah")

    def test_label_at_start_standalone(self):
        self.assertEqual(F.label_at_start("Nama"), ("nama", ""))
        self.assertEqual(F.label_at_start("NIK"), ("nik", ""))
        self.assertEqual(F.label_at_start("Tempat/Tgl Lahir"), ("ttl", ""))

    def test_label_at_start_with_value(self):
        field, rest = F.label_at_start("Kel/Desa : BABAKAN CIAMIS")
        self.assertEqual(field, "kel_desa")
        self.assertIn("babakan", rest)
        field, rest = F.label_at_start("RT/RW : 001/002")
        self.assertEqual(field, "rt_rw")
        self.assertEqual(rest, "001/002")

    def test_label_at_start_none_for_value_only(self):
        self.assertIsNone(F.label_at_start(": BUDI SANTOSO"))
        self.assertIsNone(F.label_at_start("PROVINSI JAWA BARAT"))

    def test_labels_in_text(self):
        found = F.labels_in_text(": LAKI-LAKI  Gol. Darah : O")
        self.assertEqual(found, ["gol_darah"])

    def test_looks_like_nik(self):
        self.assertTrue(F.looks_like_nik(":3273010101900001"))
        self.assertTrue(F.looks_like_nik("32 7301 010190 0001"))
        self.assertFalse(F.looks_like_nik("12345"))
        self.assertFalse(F.looks_like_nik("0012345678901234"))  # kode provinsi 00
        self.assertFalse(F.looks_like_nik("9912345678901234"))  # kode provinsi 99

    def test_parse_field_list(self):
        self.assertEqual(F.parse_field_list("nik, alamat"), ["nik", "alamat"])
        self.assertEqual(F.parse_field_list("Status-Kawin"), ["status_kawin"])
        with self.assertRaises(ValueError):
            F.parse_field_list("nik, hantu")

    def test_expand_alamat(self):
        self.assertEqual(
            F.expand_fields(["alamat"]),
            ["alamat", "rt_rw", "kel_desa", "kecamatan"],
        )

    def test_presets_and_selection(self):
        self.assertIn("foto", resolve_selection(preset="semua"))
        standar = resolve_selection(preset="standar")
        self.assertNotIn("nama", standar)
        self.assertNotIn("foto", standar)
        self.assertIn("nik", standar)
        keep = resolve_selection(keep="nama,foto")
        self.assertNotIn("nama", keep)
        self.assertNotIn("foto", keep)
        self.assertIn("nik", keep)
        self.assertEqual(resolve_selection(sensor="nik"), ["nik"])
        with self.assertRaises(ValueError):
            resolve_selection(preset="tidak-ada")


if __name__ == "__main__":
    unittest.main()
