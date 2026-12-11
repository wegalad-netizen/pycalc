"""UI-agnostic calculator engine.

Arithmetic is done with :class:`decimal.Decimal` so that base-10 sums such as
``0.1 + 0.2`` behave the way people expect. Expressions are evaluated by hand:
there is no ``eval``/``exec`` anywhere in this file.
"""

from __future__ import annotations

from decimal import (
    Decimal,
    DecimalException,
    InvalidOperation,
    ROUND_HALF_UP,
    localcontext,
)

OPS = ("+", "−", "×", "÷")
_OP_ALIASES = {"-": "−", "*": "×", "/": "÷", "x": "×", "X": "×"}

MAX_INPUT_DIGITS = 15
DISPLAY_DECIMALS = 12
MAX_HISTORY = 50

ERROR_DIV_ZERO = "Cannot divide by zero"
ERROR_OVERFLOW = "Number is too large"
ERROR_INVALID = "Invalid expression"


class CalculationError(Exception):
    """Raised when an expression cannot be evaluated."""


def _to_decimal(text: str) -> Decimal:
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError) as exc:
        raise CalculationError(ERROR_INVALID) from exc
    if not value.is_finite():
        raise CalculationError(ERROR_OVERFLOW)
    return value


def evaluate(tokens: list[str]) -> Decimal:
    """Evaluate alternating number / operator tokens with normal precedence."""
    if not tokens or len(tokens) % 2 == 0:
        raise CalculationError(ERROR_INVALID)

    for index, token in enumerate(tokens):
        if index % 2 == 0:
            if token in OPS:
                raise CalculationError(ERROR_INVALID)
        elif token not in OPS:
            raise CalculationError(ERROR_INVALID)

    with localcontext() as ctx:
        ctx.prec = 40
        try:
            values: list[Decimal] = [_to_decimal(tokens[0])]
            add_ops: list[str] = []

            index = 1
            while index < len(tokens):
                op = tokens[index]
                operand = _to_decimal(tokens[index + 1])
                if op == "×":
                    values[-1] *= operand
                elif op == "÷":
                    if operand == 0:
                        raise ZeroDivisionError
                    values[-1] /= operand
                else:
                    add_ops.append(op)
                    values.append(operand)
                index += 2

            result = values[0]
            for op, operand in zip(add_ops, values[1:]):
                result = result + operand if op == "+" else result - operand
            return result
        except ZeroDivisionError as exc:
            raise CalculationError(ERROR_DIV_ZERO) from exc
        except DecimalException as exc:
            raise CalculationError(ERROR_OVERFLOW) from exc


def _scientific(value: Decimal, decimals: int = 14) -> str:
    mantissa, exponent = f"{value:.{decimals}E}".split("E")
    mantissa = mantissa.rstrip("0").rstrip(".")
    exp = int(exponent)
    sign = "+" if exp >= 0 else "-"
    return f"{mantissa}e{sign}{abs(exp)}"


def _group(integer_part: str) -> str:
    negative = integer_part.startswith("-")
    digits = integer_part[1:] if negative else integer_part
    chunks: list[str] = []
    while len(digits) > 3:
        chunks.insert(0, digits[-3:])
        digits = digits[:-3]
    chunks.insert(0, digits or "0")
    return ("-" if negative else "") + ",".join(chunks)


def format_number(value: Decimal) -> str:
    """Format a Decimal for display: grouped, readable, never absurdly long."""
    if not value.is_finite():
        raise CalculationError(ERROR_OVERFLOW)
    if value == 0:
        return "0"

    magnitude = abs(value)
    if magnitude >= Decimal("1e16") or magnitude < Decimal("1e-9"):
        return _scientific(value)

    try:
        rounded = value.quantize(Decimal(1).scaleb(-DISPLAY_DECIMALS),
                                 rounding=ROUND_HALF_UP)
    except (InvalidOperation, DecimalException) as exc:
        raise CalculationError(ERROR_OVERFLOW) from exc

    text = format(rounded, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("", "-0"):
        return "0"

    if "." in text:
        integer_part, fraction = text.split(".", 1)
        return f"{_group(integer_part)}.{fraction}"
    return _group(text)


def format_typed(text: str) -> str:
    """Format the entry currently being typed, preserving a trailing dot."""
    if not text or text in ("-", "-0"):
        return text or "0"
    if "e" in text.lower():
        try:
            return format_number(Decimal(text))
        except (CalculationError, InvalidOperation):
            return text

    negative = text.startswith("-")
    body = text[1:] if negative else text
    has_dot = "." in body
    if has_dot:
        integer_part, fraction = body.split(".", 1)
    else:
        integer_part, fraction = body, ""

    result = _group(integer_part or "0")
    if has_dot:
        result += f".{fraction}"
    return ("-" if negative else "") + result


def _plain(value: Decimal) -> str:
    """Round a computed value and return it as a plain, parseable string."""
    if not value.is_finite():
        raise CalculationError(ERROR_OVERFLOW)
    if value == 0:
        return "0"

    magnitude = abs(value)
    if magnitude >= Decimal("1e16") or magnitude < Decimal("1e-12"):
        return _scientific(value, decimals=14)

    rounded = value.quantize(Decimal(1).scaleb(-DISPLAY_DECIMALS),
                             rounding=ROUND_HALF_UP)
    if rounded == 0:
        return "0"
    text = format(rounded, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def _count_digits(text: str) -> int:
    return sum(character.isdigit() for character in text)


class CalculatorEngine:
    """A small state machine that behaves like a pocket calculator."""

    def __init__(self) -> None:
        self._tokens: list[str] = []
        self._current = "0"
        self._awaiting_operand = False
        self._just_evaluated = False
        self._expression_after_equals = ""
        self._error: str | None = None
        self._history: list[tuple[str, str]] = []

    # ------------------------------------------------------------------ state

    @property
    def main_text(self) -> str:
        if self._error:
            return "Error"
        return format_typed(self._current)

    @property
    def expression_text(self) -> str:
        if self._error:
            return self._error
        if self._just_evaluated:
            return self._expression_after_equals

        if not self._tokens:
            return ""

        parts = [self._display_token(token) for token in self._tokens]
        if not self._awaiting_operand:
            parts.append(format_typed(self._current))
        return " ".join(parts)

    @property
    def error(self) -> str | None:
        return self._error

    @property
    def history(self) -> tuple[tuple[str, str], ...]:
        return tuple(self._history)

    def clear_history(self) -> None:
        self._history.clear()

    @staticmethod
    def _display_token(token: str) -> str:
        if token in OPS:
            return token
        try:
            return format_number(Decimal(token))
        except (CalculationError, InvalidOperation):
            return token

    # ---------------------------------------------------------------- actions

    def press(self, key: str) -> None:
        """Handle one key: a digit, operator, ``=``, ``%``, ``AC``, etc."""
        if key in "0123456789" and len(key) == 1:
            self._input_digit(key)
        elif key in (".", ","):
            self._input_dot()
        elif key in _OP_ALIASES or key in OPS:
            self._input_operator(_OP_ALIASES.get(key, key))
        elif key in ("=", "Enter", "enter", "return"):
            self._equals()
        elif key.lower() in ("ac", "clear"):
            self.clear()
        elif key in ("⌫", "Backspace", "backspace", "del", "delete"):
            self._backspace()
        elif key in ("±", "+/-", "negate"):
            self._negate()
        elif key in ("%", "percent"):
            self._percent()
        else:
            raise ValueError(f"Unknown calculator key: {key!r}")

    def clear(self) -> None:
        self._tokens.clear()
        self._current = "0"
        self._awaiting_operand = False
        self._just_evaluated = False
        self._expression_after_equals = ""
        self._error = None

    # ---------------------------------------------------------------- helpers

    def _reset_after_error(self) -> None:
        if self._error:
            self.clear()

    def _start_fresh(self) -> None:
        self._tokens.clear()
        self._current = "0"
        self._awaiting_operand = False
        self._just_evaluated = False
        self._expression_after_equals = ""
        self._error = None

    def _input_digit(self, digit: str) -> None:
        self._reset_after_error()
        if self._just_evaluated:
            self._start_fresh()
        if self._awaiting_operand:
            self._current = "0"
            self._awaiting_operand = False

        if "e" in self._current.lower():
            return
        if _count_digits(self._current) >= MAX_INPUT_DIGITS:
            return

        if self._current in ("0", "-0"):
            sign = "-" if self._current.startswith("-") else ""
            self._current = sign + digit
        else:
            self._current += digit

    def _input_dot(self) -> None:
        self._reset_after_error()
        if self._just_evaluated:
            self._start_fresh()
        if self._awaiting_operand:
            self._current = "0"
            self._awaiting_operand = False
        if "e" in self._current.lower():
            return
        if "." not in self._current:
            self._current += "."

    def _input_operator(self, op: str) -> None:
        self._reset_after_error()

        if self._just_evaluated:
            self._tokens = [self._current, op]
            self._just_evaluated = False
            self._expression_after_equals = ""
            self._awaiting_operand = True
            return

        if self._awaiting_operand:
            if self._tokens and self._tokens[-1] in OPS:
                self._tokens[-1] = op
            else:
                self._tokens.append(op)
            return

        self._tokens.append(self._current)
        self._tokens.append(op)
        self._awaiting_operand = True

    def _backspace(self) -> None:
        self._reset_after_error()

        if self._just_evaluated:
            self._just_evaluated = False
            self._expression_after_equals = ""
            # fall through: edit the result as a normal entry

        if self._awaiting_operand:
            if self._tokens and self._tokens[-1] in OPS:
                self._tokens.pop()
            if self._tokens and self._tokens[-1] not in OPS:
                self._current = self._tokens.pop()
            else:
                self._current = "0"
            self._awaiting_operand = False
            return

        if self._current in ("", "0", "-0", "-"):
            self._current = "0"
            return

        self._current = self._current[:-1]
        if self._current in ("", "-"):
            self._current = "0"

    def _negate(self) -> None:
        self._reset_after_error()

        if self._awaiting_operand:
            self._current = "-0"
            self._awaiting_operand = False
            return

        if self._current.startswith("-"):
            self._current = self._current[1:]
        else:
            self._current = "-" + self._current

    def _percent(self) -> None:
        self._reset_after_error()

        if self._awaiting_operand:
            return
        if self._just_evaluated:
            self._tokens.clear()
            self._just_evaluated = False
            self._expression_after_equals = ""

        try:
            value = _to_decimal(self._current)
            if (self._tokens and self._tokens[-1] in ("+", "−")
                    and len(self._tokens) >= 2):
                base = evaluate(self._tokens[:-1])
                value = base * value / Decimal(100)
            else:
                value = value / Decimal(100)
            self._current = _plain(value)
        except CalculationError as exc:
            self._fail(str(exc))
            return

        self._awaiting_operand = False

    def _equals(self) -> None:
        self._reset_after_error()

        if self._just_evaluated:
            return

        calc_tokens = list(self._tokens)
        if self._awaiting_operand and calc_tokens and calc_tokens[-1] in OPS:
            calc_tokens.pop()
        elif not self._awaiting_operand:
            calc_tokens.append(self._current)

        if len(calc_tokens) <= 1:
            if calc_tokens:
                try:
                    self._current = _plain(_to_decimal(calc_tokens[0]))
                except CalculationError as exc:
                    self._fail(str(exc))
                    return
            self._tokens.clear()
            self._awaiting_operand = False
            self._just_evaluated = True
            self._expression_after_equals = ""
            return

        expression = " ".join(
            self._display_token(token) for token in calc_tokens
        )
        try:
            result = evaluate(calc_tokens)
            self._current = _plain(result)
        except CalculationError as exc:
            self._fail(str(exc))
            return

        self._tokens.clear()
        self._awaiting_operand = False
        self._just_evaluated = True
        self._expression_after_equals = expression + " ="
        self._history.insert(0, (expression, format_typed(self._current)))
        del self._history[MAX_HISTORY:]

    def _fail(self, message: str) -> None:
        self._error = message
        self._tokens.clear()
        self._awaiting_operand = False
        self._just_evaluated = True
        self._expression_after_equals = ""
