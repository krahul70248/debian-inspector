#
# Copyright (c) nexB Inc. and others. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/nexB/debian-inspector for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.
#

import unittest

from debian_inspector import deps
from debian_inspector import package
from debian_inspector.version import Version


class TestArchives(unittest.TestCase):
    def test_archive_sort_key_has_no_filename(self):
        binary = package.DebArchive.from_filename("pool/pkg_2_all.deb")
        source = package.CodeArchive.from_filename("pool/pkg_2.orig.tar.gz")
        self.assertEqual(binary.to_tuple(), ("pkg", binary.version, "all"))
        self.assertEqual(source.to_tuple(), ("pkg", source.version))

    def test_grouping_mixed_objects_and_paths(self):
        first = package.DebArchive("pkg", Version.from_string("1"), "all")
        self.assertIs(package.find_latest_versions([first, "pkg_1_all.deb"])["pkg"], first)

    def test_missing_architecture_on_tied_versions(self):
        items = ["pkg_1.dsc", "pkg_1_amd64.deb"]
        self.assertEqual(package.find_latest_version(items).name, "pkg")

    def test_empty_iterator(self):
        self.assertIsNone(package.find_latest_version(iter([])))

    def test_version_requires_a_string(self):
        with self.assertRaises(ValueError):
            Version.from_string(12)

    def test_ascii_digits_in_versions(self):
        with self.assertRaises(ValueError):
            Version.from_string("१.2")

    def test_missing_revision_sorts_as_zero(self):
        native = Version(upstream="2", revision=None)
        self.assertEqual(native.compare("2"), 0)
        self.assertLess(native, Version.from_string("2-1"))


class TestRelationships(unittest.TestCase):
    def test_indented_list_entry(self):
        self.assertEqual(deps.parse_depends([" pkg "]).names, {"pkg"})

    def test_tab_before_constraint(self):
        self.assertTrue(deps.parse_depends("pkg\t(>= 2)").matches("pkg", "3"))

    def test_missing_package_raises_value_error(self):
        with self.assertRaises(ValueError):
            deps.parse_relationship("(>= 2)")

    def test_unclosed_version_is_not_an_unconditional_dependency(self):
        with self.assertRaises(ValueError):
            deps.parse_relationship("pkg (>= 2")

    def test_illegal_operator(self):
        with self.assertRaises(ValueError):
            deps.parse_relationship("pkg (=> 2)")

    def test_constraint_must_start_with_an_operator(self):
        with self.assertRaises(ValueError):
            deps.parse_relationship("pkg (2 >=)")

    def test_no_empty_alternatives(self):
        with self.assertRaises(ValueError):
            deps.parse_alternatives("pkg | | other")

    def test_reject_empty_architecture_constraint(self):
        with self.assertRaises(ValueError):
            deps.parse_relationship("pkg [  ]")

    def test_build_profiles_still_parse(self):
        dep = deps.parse_relationship("pkg (>= 1) [amd64] <!nocheck> <cross>")
        self.assertEqual(dep.architectures, ("amd64",))
        self.assertEqual(dep.version, "1")
