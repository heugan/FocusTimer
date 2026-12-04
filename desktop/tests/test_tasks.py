import unittest

from focustimer.domain.tasks import TaskBoard


class TaskBoardTests(unittest.TestCase):
    def test_edit_cleans_text_and_commit_reports_a_change(self):
        board = TaskBoard()
        board.edit("  Issue\n123 | review ")
        self.assertEqual(board.task, "Issue 123 / review")
        self.assertTrue(board.commit())
        self.assertEqual(board.committed, "Issue 123 / review")
        self.assertFalse(board.commit())
        board.edit("Issue 123 / review  ")
        self.assertFalse(board.commit())  # the same Task after cleaning

    def test_complete_clears_the_task_and_returns_it(self):
        board = TaskBoard()
        board.edit("Write report")
        board.commit()
        self.assertEqual(board.complete(), "Write report")
        self.assertEqual((board.task, board.committed), ("", ""))
        self.assertEqual(board.complete(), "")

    def test_complete_without_a_task_keeps_the_committed_one(self):
        board = TaskBoard()
        board.edit("First")
        board.commit()
        board.edit("   ")
        self.assertEqual(board.complete(), "")
        self.assertEqual(board.committed, "First")

    def test_note_is_cleaned_and_cleared(self):
        board = TaskBoard()
        self.assertEqual(board.set_note("Section\t3\u202e"), "Section 3")
        self.assertEqual(board.note, "Section 3")
        board.clear_note()
        self.assertEqual(board.note, "")


if __name__ == "__main__":
    unittest.main()
