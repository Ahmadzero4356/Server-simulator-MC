"""Boundary tests for scenario.validate. Run: python3 -I -m unittest discover -s tools/sim -p 'test_*.py'"""

import unittest

import scenario as sc


def steps(*items):
    return {"steps": list(items)}


class ScenarioBoundaryTests(unittest.TestCase):
    def test_valid_scenario_passes(self):
        sc.validate(steps({"cmd": "plugins", "expect": "GriefPrevention"}, {"cmd": "skript reload all"}))

    def test_disallowed_command_rejected(self):
        with self.assertRaisesRegex(ValueError, "not in the allowlist"):
            sc.validate(steps({"cmd": "stop"}))

    def test_empty_steps_rejected(self):
        with self.assertRaises(ValueError):
            sc.validate({"steps": []})

    def test_missing_steps_key_rejected(self):
        with self.assertRaises(ValueError):
            sc.validate({})

    def test_max_steps_boundary(self):
        sc.validate(steps(*[{"cmd": "list"}] * sc.MAX_STEPS))
        with self.assertRaisesRegex(ValueError, "steps must be"):
            sc.validate(steps(*[{"cmd": "list"}] * (sc.MAX_STEPS + 1)))

    def test_max_cmd_len_boundary(self):
        ok = "list " + "a" * (sc.MAX_CMD_LEN - 5)
        self.assertEqual(len(ok), sc.MAX_CMD_LEN)
        sc.validate(steps({"cmd": ok}))
        with self.assertRaisesRegex(ValueError, "command length"):
            sc.validate(steps({"cmd": ok + "a"}))

    def test_whole_word_match_only(self):
        for bad in ("listfoo", "pluginsX", "tpsx", "versions", "skriptreload"):
            with self.subTest(cmd=bad), self.assertRaises(ValueError):
                sc.validate(steps({"cmd": bad}))

    def test_allowed_forms_pass(self):
        for good in ("list", "tps", "tps 20", "version", "plugins", "skript reload all", "adminaction x"):
            with self.subTest(cmd=good):
                sc.validate(steps({"cmd": good}))

    def test_control_characters_rejected(self):
        with self.assertRaisesRegex(ValueError, "control characters"):
            sc.validate(steps({"cmd": "list\nstop"}))

    def test_non_string_expect_rejected(self):
        with self.assertRaisesRegex(ValueError, "'expect' must be a string"):
            sc.validate(steps({"cmd": "list", "expect": 1}))

    def test_non_string_cmd_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be a string"):
            sc.validate(steps({"cmd": 5}))


if __name__ == "__main__":
    unittest.main()
