"""Tests for the PyCalc arithmetic engine. Run from the project root:

    python3 -m unittest discover -s tests -v
"""

import unittest

from calcapp.engine import (
    CalculationError,
    CalculatorEngine,
    evaluate,
)


def calc(*keys):
    engine = CalculatorEngine()
    for key in keys:
        engine.press(key)
    return engine


def type_number(engine, text):
    for char in text:
        engine.press(char)


class ArithmeticTests(unittest.TestCase):
    def test_simple_addition(self):
        engine = calc("2", "+", "3", "=")
        self.assertEqual(engine.main_text, "5")
        self.assertEqual(engine.expression_text, "2 + 3 =")

    def test_precedence(self):
        engine = calc("2", "+", "3", "×", "4", "=")
        self.assertEqual(engine.main_text, "14")

    def test_decimal_arithmetic_is_exact(self):
        engine = calc("0", ".", "1", "+", "0", ".", "2", "=")
        self.assertEqual(engine.main_text, "0.3")

    def test_division(self):
        engine = calc("1", "0", "÷", "4", "=")
        self.assertEqual(engine.main_text, "2.5")

    def test_repeating_decimal_is_rounded(self):
        engine = calc("1", "÷", "3", "=")
        self.assertEqual(engine.main_text, "0.333333333333")

    def test_division_by_zero(self):
        engine = calc("1", "÷", "0", "=")
        self.assertEqual(engine.main_text, "Error")
        self.assertEqual(engine.expression_text, "Cannot divide by zero")
        self.assertIsNotNone(engine.error)

    def test_recovers_after_error(self):
        engine = calc("1", "÷", "0", "=", "7")
        self.assertEqual(engine.main_text, "7")
        self.assertIsNone(engine.error)

    def test_operator_can_be_replaced(self):
        engine = calc("5", "+", "×", "3", "=")
        self.assertEqual(engine.main_text, "15")

    def test_chain_after_equals(self):
        engine = calc("2", "+", "3", "=", "×", "4", "=")
        self.assertEqual(engine.main_text, "20")

    def test_typing_after_equals_starts_fresh(self):
        engine = calc("2", "+", "3", "=", "9")
        self.assertEqual(engine.main_text, "9")
        self.assertEqual(engine.expression_text, "")

    def test_negative_number(self):
        engine = calc("5", "±", "+", "2", "=")
        self.assertEqual(engine.main_text, "-3")

    def test_negative_result(self):
        engine = calc("2", "−", "5", "=")
        self.assertEqual(engine.main_text, "-3")


class PercentTests(unittest.TestCase):
    def test_plain_percent(self):
        engine = calc("5", "0", "%")
        self.assertEqual(engine.main_text, "0.5")

    def test_percent_of_left_operand_for_addition(self):
        engine = calc("2", "0", "0", "+", "1", "0", "%")
        self.assertEqual(engine.main_text, "20")
        self.assertEqual(engine.expression_text, "200 + 20")
        engine.press("=")
        self.assertEqual(engine.main_text, "220")

    def test_percent_for_multiplication(self):
        engine = calc("2", "0", "0", "×", "1", "0", "%", "=")
        self.assertEqual(engine.main_text, "20")


class EntryTests(unittest.TestCase):
    def test_grouping_while_typing(self):
        engine = CalculatorEngine()
        type_number(engine, "1234567")
        self.assertEqual(engine.main_text, "1,234,567")

    def test_leading_dot(self):
        engine = calc(".", "5")
        self.assertEqual(engine.main_text, "0.5")

    def test_leading_zeroes_are_ignored(self):
        engine = calc("0", "0", "5")
        self.assertEqual(engine.main_text, "5")

    def test_backspace(self):
        engine = calc("1", "2", "⌫")
        self.assertEqual(engine.main_text, "1")

    def test_backspace_edits_pending_operand(self):
        engine = calc("5", "+", "3", "⌫", "2", "=")
        self.assertEqual(engine.main_text, "7")

    def test_backspace_removes_dangling_operator(self):
        engine = calc("5", "+", "⌫")
        self.assertEqual(engine.main_text, "5")
        self.assertEqual(engine.expression_text, "")

    def test_input_is_capped(self):
        engine = CalculatorEngine()
        type_number(engine, "12345678901234567890")
        digits = sum(character.isdigit() for character in engine.main_text)
        self.assertEqual(digits, 15)

    def test_clear(self):
        engine = calc("9", "9", "AC")
        self.assertEqual(engine.main_text, "0")
        self.assertEqual(engine.expression_text, "")


class FormattingTests(unittest.TestCase):
    def test_grouped_result(self):
        engine = calc("1", "2", "3", "4", "×", "1", "0", "0", "0", "=")
        self.assertEqual(engine.main_text, "1,234,000")

    def test_small_scientific_notation(self):
        engine = CalculatorEngine()
        type_number(engine, "1")
        engine.press("÷")
        type_number(engine, "10000000000000")
        engine.press("=")
        self.assertIn("e-", engine.main_text)

    def test_large_scientific_notation(self):
        engine = CalculatorEngine()
        type_number(engine, "999999999999999")
        engine.press("×")
        type_number(engine, "999999999999999")
        engine.press("=")
        self.assertIn("e+", engine.main_text)
        self.assertIsNone(engine.error)

    def test_scientific_display_does_not_crash(self):
        engine = CalculatorEngine()
        type_number(engine, "1000000")
        engine.press("×")
        type_number(engine, "1000000")
        engine.press("=")
        self.assertEqual(engine.main_text, "1,000,000,000,000")


class HistoryTests(unittest.TestCase):
    def test_history_records_calculation(self):
        engine = calc("2", "+", "3", "=")
        self.assertEqual(engine.history[0], ("2 + 3", "5"))

    def test_history_is_cleared(self):
        engine = calc("2", "+", "3", "=")
        engine.clear_history()
        self.assertEqual(engine.history, ())

    def test_history_is_capped(self):
        engine = CalculatorEngine()
        for _ in range(55):
            engine.press("AC")
            for key in ("1", "+", "1", "="):
                engine.press(key)
        self.assertEqual(len(engine.history), 50)


class PublicApiTests(unittest.TestCase):
    def test_ascii_operator_aliases(self):
        engine = calc("6", "*", "7", "Enter")
        self.assertEqual(engine.main_text, "42")

    def test_word_actions(self):
        engine = calc("1", "2", "Backspace")
        self.assertEqual(engine.main_text, "1")

    def test_invalid_key_raises(self):
        with self.assertRaises(ValueError):
            CalculatorEngine().press("?")

    def test_evaluate_rejects_bad_tokens(self):
        with self.assertRaises(CalculationError):
            evaluate(["1", "+"])

    def test_clear_keeps_history(self):
        engine = calc("2", "+", "3", "=", "AC")
        self.assertEqual(len(engine.history), 1)


if __name__ == "__main__":
    unittest.main()
