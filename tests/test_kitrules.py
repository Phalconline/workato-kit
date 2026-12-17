"""lib/kitrules.py: who owns a file, and what a line of a kit file must not hold.

scripts/check_kit_files.py and scripts/check_leaks.py both read these rules;
tests/test_check_kit_files.py covers each shape. Every token below is built at run time.
"""

import copy
import unittest

from lib import kitrules
from tests import support

LONG_NUMBER = "1" * 5
FOREIGN_CODE = "[" + "XY" + "]"
PRIVATE_HOST = "intranet." + "corp.invalid"
PROJECT_NAME = "Harbor " + "Dispatch"


class OwnershipTests(unittest.TestCase):
    def test_the_kit_owns_its_scripts_rules_and_setup_docs(self):
        for path in ("scripts/check_leaks.py", "AGENTS.md", "docs/setup/workato.md"):
            with self.subTest(path=path):
                self.assertTrue(kitrules.kit_owned(path))

    def test_the_workspace_owns_its_folder_its_project_docs_and_its_own_scripts(self):
        for path in (
            "workato/workspaces/acme/registry.json",
            "docs/sales-orders/README.md",
            "scripts/ws_report.py",
            "tmp/notes.md",
        ):
            with self.subTest(path=path):
                self.assertFalse(kitrules.kit_owned(path))


class LineTests(unittest.TestCase):
    def test_the_shape_of_an_id_a_code_and_a_private_host_are_found(self):
        line = f"see {LONG_NUMBER}, {FOREIGN_CODE} and https://{PRIVATE_HOST}/x"
        kinds = {kind for kind, _token in kitrules.line_findings(line)}
        self.assertEqual(kinds, {"NUMBER", "CODE", "HOST"})

    def test_the_examples_and_public_documentation_pass(self):
        line = "Acme uses [SO] Sales Orders, see https://docs.workato.com/ and ops@example.com"
        self.assertEqual(list(kitrules.line_findings(line)), [])

    def test_a_host_of_the_vendor_that_addresses_one_workspace_is_private(self):
        self.assertTrue(kitrules.public_host("www.workato.com"))
        self.assertFalse(kitrules.public_host("webhooks" + ".workato.com"))


class WorkspaceNameTests(unittest.TestCase):
    def test_a_project_name_of_two_words_is_a_name_a_kit_file_must_not_hold(self):
        registry = copy.deepcopy(support.REGISTRY)
        first = next(iter(registry["projects"].values()))
        first["name"] = PROJECT_NAME
        support.fake_workspace(self, registry)
        names = kitrules.workspace_names()
        found = [kind for kind, _token in kitrules.line_findings(f"for {PROJECT_NAME}.", names)]
        self.assertEqual(found, ["NAME"])

    def test_without_a_workspace_there_are_no_names(self):
        support.fake_repository(self)
        self.assertEqual(kitrules.workspace_names(), [])


if __name__ == "__main__":
    unittest.main()
