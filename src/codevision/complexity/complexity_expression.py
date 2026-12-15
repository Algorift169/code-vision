from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


_CONFIDENCE_RANK = {"unknown": 0, "low": 1, "medium": 2, "high": 3}


@dataclass(frozen=True, slots=True)
class ComplexityTerm:
    variables: tuple[str, ...] = ()
    logarithmic: bool = False
    logarithmic_variable: str | None = None
    exponential: bool = False
    unknown: bool = False

    @property
    def is_constant(self) -> bool:
        return not self.variables and not self.logarithmic and not self.exponential and not self.unknown

    @property
    def rank(self) -> tuple[int, int, int, int]:
        if self.unknown:
            return (4, 0, 0, 0)
        if self.exponential:
            return (3, len(self.variables), int(self.logarithmic), 0)
        if self.variables:
            return (2, len(self.variables), int(self.logarithmic), 0)
        if self.logarithmic:
            return (1, 0, 1, 0)
        return (0, 0, 0, 0)

    def combine(self, other: ComplexityTerm) -> ComplexityTerm:
        if self.unknown or other.unknown:
            return ComplexityTerm(unknown=True)
        variables = tuple(sorted((*self.variables, *other.variables)))
        return ComplexityTerm(
            variables=variables,
            logarithmic=self.logarithmic or other.logarithmic,
            logarithmic_variable=self.logarithmic_variable or other.logarithmic_variable,
            exponential=self.exponential or other.exponential,
        )

    def __str__(self) -> str:
        if self.unknown:
            return "?"
        if self.is_constant:
            return "1"
        if self.exponential:
            variable = self.variables[0] if self.variables else "n"
            return f"2^{variable}"

        factors: list[str] = []
        counts: dict[str, int] = {}
        for variable in self.variables:
            counts[variable] = counts.get(variable, 0) + 1
        for variable in sorted(counts):
            count = counts[variable]
            if count == 1:
                factors.append(variable)
            else:
                factors.append(f"{variable}{_superscript(count)}")
        if self.logarithmic:
            log_variable = self.logarithmic_variable or (self.variables[0] if self.variables else "n")
            factors.append(f"log {log_variable}")
        return " ".join(factors) or "1"


@dataclass(frozen=True, slots=True)
class ComplexityExpression:
    terms: tuple[ComplexityTerm, ...] = (ComplexityTerm(),)
    confidence: str = "high"
    evidence: tuple[str, ...] = field(default_factory=tuple)

    @classmethod
    def constant(cls, confidence: str = "high", evidence: Iterable[str] = ()) -> ComplexityExpression:
        return cls((ComplexityTerm(),), confidence, tuple(evidence))

    @classmethod
    def linear(cls, variable: str = "n", confidence: str = "high", evidence: Iterable[str] = ()) -> ComplexityExpression:
        return cls((ComplexityTerm(variables=(variable,)),), confidence, tuple(evidence))

    @classmethod
    def logarithmic(cls, variable: str = "n", confidence: str = "high", evidence: Iterable[str] = ()) -> ComplexityExpression:
        return cls((ComplexityTerm(logarithmic=True, logarithmic_variable=variable),), confidence, tuple(evidence))

    @classmethod
    def exponential(cls, variable: str = "n", confidence: str = "high", evidence: Iterable[str] = ()) -> ComplexityExpression:
        return cls((ComplexityTerm(variables=(variable,), exponential=True),), confidence, tuple(evidence))

    @classmethod
    def unknown(cls, evidence: Iterable[str] = ()) -> ComplexityExpression:
        return cls((ComplexityTerm(unknown=True),), "unknown", tuple(evidence))

    @property
    def is_unknown(self) -> bool:
        return any(term.unknown for term in self.terms)

    def with_confidence(self, confidence: str) -> ComplexityExpression:
        return ComplexityExpression(self.terms, _lower_confidence(self.confidence, confidence), self.evidence)

    def add(self, other: ComplexityExpression) -> ComplexityExpression:
        return ComplexityExpression(
            _simplify_terms((*self.terms, *other.terms)),
            _lower_confidence(self.confidence, other.confidence),
            _merge_evidence(self.evidence, other.evidence),
        )

    def multiply(self, other: ComplexityExpression) -> ComplexityExpression:
        if self.is_unknown or other.is_unknown:
            return ComplexityExpression.unknown(_merge_evidence(self.evidence, other.evidence))
        combined = [left.combine(right) for left in self.terms for right in other.terms]
        return ComplexityExpression(
            _simplify_terms(combined),
            _lower_confidence(self.confidence, other.confidence),
            _merge_evidence(self.evidence, other.evidence),
        )

    def maximum(self, other: ComplexityExpression) -> ComplexityExpression:
        return self.add(other)

    def dominant_term(self) -> ComplexityTerm:
        return max(self.terms, key=lambda term: term.rank)

    def to_string(self) -> str:
        if self.is_unknown:
            return "O(?)"
        terms = [str(term) for term in self.terms]
        return f"O({' + '.join(terms)})"

    def __str__(self) -> str:
        return self.to_string()


def _simplify_terms(terms: Iterable[ComplexityTerm]) -> tuple[ComplexityTerm, ...]:
    unique: dict[tuple[object, ...], ComplexityTerm] = {}
    for term in terms:
        key = (
            term.unknown,
            term.exponential,
            term.logarithmic,
            term.logarithmic_variable,
            tuple(sorted(term.variables)),
        )
        unique[key] = term
    normalized = tuple(unique.values())
    if any(term.unknown for term in normalized):
        return (ComplexityTerm(unknown=True),)
    if not normalized:
        return (ComplexityTerm(),)
    dominant = max(normalized, key=lambda term: term.rank)
    return tuple(sorted((term for term in normalized if term.rank == dominant.rank), key=str))


def _lower_confidence(left: str, right: str) -> str:
    return min((left, right), key=lambda value: _CONFIDENCE_RANK.get(value, 0))


def _merge_evidence(left: Iterable[str], right: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys((*left, *right)))


def _superscript(value: int) -> str:
    digits = {"0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹"}
    return "".join(digits[digit] for digit in str(value))


__all__ = ["ComplexityExpression", "ComplexityTerm"]
