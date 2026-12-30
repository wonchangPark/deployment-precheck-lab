import unittest
from unittest.mock import Mock

from lab import Catalog, release


class PrecheckTests(unittest.TestCase):
    def setUp(self):
        self.catalog = Catalog()
        self.pinned = self.catalog.tag
        self.trace = []
        self.migrate = Mock(side_effect=self.migration)
        self.rollout = Mock(side_effect=self.start)
        self.after_check = lambda: None
        self.can_migrate = True

    def migration(self):
        self.trace.append("migrate")
        self.after_check()
        return self.can_migrate

    def start(self, item):
        self.trace.append("start:" + item)
        return item in self.catalog.available

    def check_run(self, expected, sequence):
        outcome = release(self.pinned, self.catalog, self.migrate, self.rollout)
        self.assertEqual(outcome, expected)
        self.assertEqual(self.trace, sequence)
        print(f"{self._testMethodName} | {outcome} | "
              f"migrate={self.migrate.call_count} | rollout={self.rollout.call_count} | "
              f"{', '.join(self.trace) or 'no downstream calls'}")

    def test_1_available(self):
        self.check_run("started", ["migrate", "start:artifact-A"])

    def test_2_missing_before_check(self):
        self.catalog.available.remove(self.pinned)
        self.check_run("not_verified", [])
        self.migrate.assert_not_called()
        self.rollout.assert_not_called()

    def test_3_unreachable_with_artifact_present(self):
        self.catalog.query_error = True
        self.assertIn(self.pinned, self.catalog.available)
        self.check_run("not_verified", [])
        self.migrate.assert_not_called()
        self.rollout.assert_not_called()

    def test_4_tag_moved_after_resolution(self):
        self.catalog.tag = "artifact-B"
        self.check_run("started", ["migrate", "start:artifact-A"])
        self.rollout.assert_called_once_with("artifact-A")

    def test_5_migration_failed(self):
        self.can_migrate = False
        self.check_run("migration_failed", ["migrate"])
        self.rollout.assert_not_called()

    def test_6_deleted_after_check_before_start(self):
        self.after_check = lambda: self.catalog.available.remove(self.pinned)
        self.check_run("artifact_unavailable_at_start", ["migrate", "start:artifact-A"])
        self.rollout.assert_called_once_with(self.pinned)


if __name__ == "__main__":
    unittest.main(verbosity=2)
