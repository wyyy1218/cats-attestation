#!/usr/bin/env python3
from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Violation:
    rule_id: str
    severity: str
    reason: str
    evidence: str


ALLOWED_BOOL_OPS = (ast.And, ast.Or)
ALLOWED_UNARY_OPS = (ast.Not,)
ALLOWED_CMP_OPS = (ast.Eq, ast.NotEq)


def _normalize_policy_literal(value: Any) -> Any:
    if isinstance(value, str):
        v = value.strip().lower()
        if v == "true":
            return True
        if v == "false":
            return False
    return value


def _eval_condition(expr: str, env: dict[str, Any]) -> bool:
    """在受限语法下求值布尔表达式（如 quote_valid == true and event_log_valid == true）。

    允许：env 中的标识符；true/false/数字/字符串字面量；运算符 ==、!=、and、or、not。
    """
    tree = ast.parse(expr, mode="eval")

    def walk(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return walk(node.body)

        if isinstance(node, ast.BoolOp) and isinstance(node.op, ALLOWED_BOOL_OPS):
            values = [bool(walk(v)) for v in node.values]
            if isinstance(node.op, ast.And):
                return all(values)
            return any(values)

        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ALLOWED_UNARY_OPS):
            return not bool(walk(node.operand))

        if isinstance(node, ast.Compare) and len(node.ops) == 1 and len(node.comparators) == 1:
            op = node.ops[0]
            if not isinstance(op, ALLOWED_CMP_OPS):
                raise ValueError("unsupported compare operator")
            left = walk(node.left)
            right = walk(node.comparators[0])
            if isinstance(op, ast.Eq):
                return left == right
            return left != right

        if isinstance(node, ast.Name):
            if node.id.lower() == "true":
                return True
            if node.id.lower() == "false":
                return False
            if node.id not in env:
                raise ValueError(f"unknown identifier: {node.id}")
            return env[node.id]

        if isinstance(node, ast.Constant):
            return _normalize_policy_literal(node.value)

        raise ValueError(f"unsupported expression node: {type(node).__name__}")

    result = walk(tree)
    return bool(result)


def evaluate_policy(*, policy: dict[str, Any], claims: dict[str, Any]) -> tuple[list[Violation], list[str]]:
    rules = policy.get("rules", [])
    if not isinstance(rules, list):
        rules = []

    violations: list[Violation] = []
    recommended: list[str] = []

    for rule in rules:
        if not isinstance(rule, dict):
            continue
        rid = str(rule.get("id", ""))
        severity = str(rule.get("severity", "low"))
        name = str(rule.get("name", rid))
        cond = str(rule.get("condition", ""))
        action = str(rule.get("action", "")).strip()

        if not cond:
            continue

        try:
            passed = _eval_condition(cond, claims)
        except (ValueError, SyntaxError, TypeError) as e:
            violations.append(
                Violation(
                    rule_id=rid or "policy_parse_error",
                    severity="high",
                    reason=f"policy condition evaluation failed: {e}",
                    evidence=cond,
                )
            )
            continue

        if not passed:
            violations.append(
                Violation(
                    rule_id=rid or "unknown_rule",
                    severity=severity,
                    reason=name,
                    evidence=cond,
                )
            )
            if action:
                recommended.append(action)

    # 推荐动作去重且保持顺序
    seen: set[str] = set()
    deduped: list[str] = []
    for a in recommended:
        if a not in seen:
            seen.add(a)
            deduped.append(a)
    return violations, deduped

