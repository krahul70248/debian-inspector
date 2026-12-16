#
# Copyright (c) nexB Inc. and others. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/nexB/debian-inspector for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.
#

import io
import subprocess
import sys
import unittest

from debian_inspector import debcon as dc


class TestControlIO(unittest.TestCase):
    def test_empty_stream(self):
        self.assertEqual(dict(dc.Debian822(io.StringIO())), {})

    def test_tabs_and_no_space(self):
        self.assertEqual(dc.Debian822(["Key:val", "Next:\tok"]).to_dict(), {"key": "val", "next": "ok"})

    def test_readlines_newlines(self):
        self.assertEqual(dc.Debian822(["Name: a\r\n", "Size: 42\n"])["Name"], "a")

    def test_continuation(self):
        self.assertEqual(dc.Debian822(["Description: title", " body"])["description"], "title\n body")

    def test_subclass_factory(self):
        class Control(dc.Debian822):
            pass

        self.assertIsInstance(Control.from_string("Package: example"), Control)

    def test_text_output(self):
        stream = io.StringIO()
        dc.Debian822({"name": "café"}).dump(stream)
        self.assertEqual(stream.getvalue(), "Name: café\n")

    def test_binary_output(self):
        stream = io.BytesIO()
        dc.Debian822({"name": "café"}).dump(stream)
        self.assertEqual(stream.getvalue(), "Name: café\n".encode())

    def test_error_identifies_invalid_type(self):
        with self.assertRaisesRegex(TypeError, "int"):
            dc.Debian822(42)

    def test_normalize_sha512(self):
        self.assertEqual(dc.normalize_control_field_name("checksums-sha512"), "Checksums-SHA512")

    def test_pairs_unchanged(self):
        self.assertEqual(dc.Debian822([("Name", "a")])["name"], "a")


class TestControlFields(unittest.TestCase):
    def test_first_body_indentation(self):
        self.assertEqual(dc.DescriptionField.from_value("Title\n  code").text, " code")

    def test_literal_dot_prefix(self):
        self.assertEqual(dc.from_formatted_text("Title\n .config"), "Title\n.config")

    def test_leading_blank_marker(self):
        self.assertEqual(dc.DescriptionField.from_value("Title\n .\n body").text, "\nbody")

    def test_write_preformatted(self):
        self.assertEqual(dc.DescriptionField("Title", " code").dumps(), "Title\n  code")

    def test_empty_file_field(self):
        self.assertEqual(dc.FileField.from_value(None).dumps(), "")

    def test_empty_file_list_lines(self):
        field = dc.FilesField.from_value("\n abc 42 f.tar\n  \n")
        self.assertEqual(len(field.values), 1)

    def test_collect_file_blank_line(self):
        self.assertEqual(list(dc.collect_file("\n abc 42 f.tar")), [("f.tar", "42", "abc")])

    def test_maintainer_in_fresh_process(self):
        subprocess.run([sys.executable, "-c",
                        "from debian_inspector.debcon import MaintainerField as M\n"
                        "assert M.from_value('Dev <a@example.com>').name == 'Dev'"], check=True)

    def test_empty_maintainer(self):
        self.assertEqual(dc.MaintainerField.from_value(None).dumps(), "")

    def test_comma_in_maintainer(self):
        field = dc.MaintainerField.from_value('"Doe, Jo" <jo@example.com>')
        self.assertEqual(dc.MaintainerField.from_value(field.dumps()), field)
