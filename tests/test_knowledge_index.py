import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "knowledge_index.py"


def write_note(root: Path, name: str, body: str) -> Path:
    path = root / "knowledge" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(body).lstrip(), encoding="utf-8")
    return path


def run_cli(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        text=True,
        capture_output=True,
        check=False,
    )


class KnowledgeIndexTest(unittest.TestCase):
    def test_head_reads_minimal_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_note(
                root,
                "sleep-emotion.md",
                """
                ---
                disciplines:
                  - neuroscience
                  - psychology
                description: "睡眠不足会增加负性情绪反应。"
                ---

                # Sleep And Emotion
                """,
            )

            result = run_cli(root, "head", "knowledge/sleep-emotion.md")

            self.assertEqual(result.returncode, 0, result.stderr)
            metadata = json.loads(result.stdout)
            self.assertEqual(metadata["path"], "knowledge/sleep-emotion.md")
            self.assertEqual(metadata["disciplines"], ["neuroscience", "psychology"])
            self.assertEqual(metadata["description"], "睡眠不足会增加负性情绪反应。")

    def test_search_matches_filename_disciplines_and_description(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_note(
                root,
                "sleep-emotion.md",
                """
                ---
                disciplines:
                  - neuroscience
                  - psychology
                description: "睡眠不足会增加焦虑风险。"
                ---

                # Sleep And Emotion
                """,
            )
            write_note(
                root,
                "entropy-thinking.md",
                """
                ---
                disciplines:
                  - physics
                description: "熵可以帮助理解系统不确定性。"
                ---

                # Entropy Thinking
                """,
            )

            by_discipline = run_cli(root, "search", "psychology")
            by_description = run_cli(root, "search", "焦虑")
            by_filename = run_cli(root, "search", "entropy")

            self.assertEqual(
                [item["path"] for item in json.loads(by_discipline.stdout)["entries"]],
                ["knowledge/sleep-emotion.md"],
            )
            self.assertEqual(
                [item["path"] for item in json.loads(by_description.stdout)["entries"]],
                ["knowledge/sleep-emotion.md"],
            )
            self.assertEqual(
                [item["path"] for item in json.loads(by_filename.stdout)["entries"]],
                ["knowledge/entropy-thinking.md"],
            )

    def test_check_reports_missing_required_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_note(
                root,
                "missing-description.md",
                """
                ---
                disciplines:
                  - psychology
                ---

                # Missing Description
                """,
            )

            result = run_cli(root, "check")

            self.assertEqual(result.returncode, 1)
            self.assertIn("missing required frontmatter field 'description'", result.stderr)

    def test_check_reports_disciplines_that_are_not_a_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_note(
                root,
                "bad-disciplines.md",
                """
                ---
                disciplines: psychology
                description: "Bad metadata."
                ---

                # Bad Disciplines
                """,
            )

            result = run_cli(root, "check")

            self.assertEqual(result.returncode, 1)
            self.assertIn("frontmatter field 'disciplines' must be a list", result.stderr)


if __name__ == "__main__":
    unittest.main()
