from pathlib import Path
import shutil
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import audit
import validate


class AuditTests(unittest.TestCase):
    def test_config_precedence_and_disabled_options(self):
        first = audit.parse_config('CONFIG_A=m\nCONFIG_B="two words"\nCONFIG_Z=n\n')
        first.update(audit.parse_config('# CONFIG_A is not set\nCONFIG_Z=y\n'))
        self.assertEqual(first, {"CONFIG_A": "n", "CONFIG_B": '"two words"', "CONFIG_Z": "y"})

    def test_kconfig_declarations_do_not_count_comments_or_help(self):
        text = '# config FAKE\nmenuconfig REAL\nconfig NEXT # trailing comment\n\thelp\n\t  CONFIG_NOT_A_DECLARATION\n'
        self.assertEqual(audit.declarations(text), ["REAL", "NEXT"])

    def test_module_hard_and_soft_dependencies_are_distinct(self):
        text = 'module\tsize\tsha256\tdepends\tsoftdep\nfoo.ko\t10\tabc\ta,b\tpre: c\n'
        graph = audit.module_graph(text)
        self.assertEqual(graph[0]["hard_dependencies"], ["a", "b"])
        self.assertEqual(graph[0]["softdep"], "pre: c")

    def test_changed_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(validate.ROOT / "porting", root / "porting",
                            ignore=shutil.ignore_patterns("__pycache__", "generated"))
            validate.validate(root)
            config = root / "porting/reference/6.1/peridot_GKI.config"
            config.write_text(config.read_text() + "\nCONFIG_UNREVIEWED=y\n")
            with self.assertRaisesRegex(AssertionError, "Reference changed"):
                validate.validate(root)


if __name__ == "__main__":
    unittest.main()
