"""Exercise the reset command with no Tk window or Canvas connection."""

import sys
import unittest
from unittest.mock import Mock, patch

import publish_script as publishing


class ResetWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.api = Mock()
        self.api.post.return_value = {"id": 202}
        self.course = publishing.Course(
            {"id": 101, "course_code": "BP_TEST123", "name": "Test course"},
            api_link=self.api,
        )
        self.course.unset_as_blueprint = Mock()
        self.course.set_as_blueprint = Mock()
        self.course.get_parent_course = Mock(return_value={"id": 50})
        self.course.import_course = Mock()

    def run_command(self, approved):
        with (
            patch.object(publishing, "__name__", "__main__"),
            patch.object(sys, "argv", ["publish_script.py", "BP_TEST123", "reset"]),
            patch.object(publishing.ttk, "Progressbar"),
            patch.object(publishing.tk, "Button"),
            patch.object(publishing.messagebox, "askyesno", return_value=approved) as confirm,
        ):
            publishing.setup_main_ui(bp_course=self.course, window=Mock(), status_label=Mock())
            confirm.assert_called_once()

    def test_declining_reset_leaves_the_course_untouched(self):
        self.run_command(False)
        self.course.unset_as_blueprint.assert_not_called()
        self.course.set_as_blueprint.assert_not_called()
        self.course.import_course.assert_not_called()
        self.assertEqual(self.api.mock_calls, [])
        self.assertEqual(self.course.id, 101)

    def test_confirmed_reset_imports_into_the_new_course(self):
        self.run_command(True)
        self.course.unset_as_blueprint.assert_called_once()
        self.api.post.assert_called_once_with("/courses/101/reset_content")
        self.assertEqual(self.course.id, 202)
        self.course.import_course.assert_called_once()
        self.course.set_as_blueprint.assert_called_once()

    def test_failed_import_restores_blueprint_status(self):
        self.course.import_course.side_effect = RuntimeError("Import failed")
        with self.assertRaisesRegex(RuntimeError, "Import failed"):
            self.run_command(True)
        self.course.set_as_blueprint.assert_called_once()
