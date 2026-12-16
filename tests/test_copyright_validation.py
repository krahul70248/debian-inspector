#
# Copyright (c) nexB Inc. and others. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/nexB/debian-inspector for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.
#

import unittest

from debian_inspector import copyright as dep5
from debian_inspector.deb822 import get_paragraphs_as_field_groups


URL = "https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/"
HEADER = "Format: " + URL
FILES = "Files: *\nCopyright: 2020 Example\nLicense: MIT"
LICENSE = "License: MIT\n Example terms"


class TestCopyrightValidation(unittest.TestCase):
    def test_parsed_header_has_a_bare_url(self):
        doc = dep5.DebianCopyright.from_text(HEADER)
        self.assertTrue(doc.get_header().is_valid(strict=True))

    def test_strict_document_with_no_unknown_sections(self):
        doc = dep5.DebianCopyright.from_text("\n\n".join((HEADER, FILES, LICENSE)))
        self.assertTrue(doc.is_valid(strict=True))

    def test_strict_mode_rejects_an_incomplete_extra_license(self):
        doc = dep5.DebianCopyright.from_text(HEADER + "\n\n" + FILES + "\n\nLicense: MIT")
        self.assertFalse(doc.is_valid(strict=True))
        self.assertTrue(doc.is_valid())

    def test_strict_standalone_license_requires_text(self):
        self.assertFalse(dep5.CopyrightLicenseParagraph(license="MIT").is_valid(strict=True))

    def test_inline_license_does_not_replace_copyright(self):
        self.assertFalse(dep5.CopyrightFilesParagraph(files="*", license="MIT\n terms").is_valid())

    def test_unknown_format_version_is_not_a_prefix_match(self):
        self.assertFalse(dep5.is_machine_readable_copyright(HEADER.replace("1.0/", "1.01/")))

    def test_format_field_allows_tab(self):
        self.assertTrue(dep5.is_machine_readable_copyright("Format:\t" + URL))

    def test_unknown_stanzas_remain_invalid_in_strict_mode(self):
        for stanzas in ((FILES, HEADER), (HEADER, HEADER, FILES), (HEADER, FILES, "Other: test"),
                        (FILES, LICENSE), (HEADER,)):
            with self.subTest(stanzas=stanzas):
                doc = dep5.DebianCopyright.from_text("\n\n".join(stanzas))
                self.assertFalse(doc.is_valid(strict=True))


class TestLineNumbers(unittest.TestCase):
    def test_empty_field_keeps_declaration_position(self):
        fields = list(get_paragraphs_as_field_groups("Name: foo\nLicense:\n"))[0]
        self.assertEqual((fields[1].start_line, fields[1].end_line), (2, 2))
        self.assertEqual(fields[1].text, "")

    def test_merged_notes_begin_after_header(self):
        doc = dep5.DebianCopyright.from_text(HEADER + "\n\nfirst\nsecond")
        self.assertEqual(doc.paragraphs[-1].get_first_last_line_numbers(), (3, 4))

    def test_two_stanza_license_recovery(self):
        doc = dep5.DebianCopyright.from_text("License:\n\nUnindented terms")
        self.assertEqual(len(doc.paragraphs), 1)
        self.assertEqual(doc.paragraphs[0].license.text, "Unindented terms")

    def test_empty_license_after_header_keeps_location(self):
        doc = dep5.DebianCopyright.from_text(HEADER + "\n\nLicense:\n\nUnindented terms")
        self.assertEqual(doc.paragraphs[-1].get_field_line_numbers("license"), (3, 5))

    def test_unknown_run_next_to_a_named_extension(self):
        doc = dep5.DebianCopyright.from_text("X-Note: note\n\nfirst\nsecond")
        self.assertEqual(len(doc.paragraphs), 2)
        self.assertEqual(doc.paragraphs[-1].get_first_last_line_numbers(), (3, 4))
