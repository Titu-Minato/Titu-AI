"""
Step-by-step calculator for Titu AI.
Safely parses arithmetic using Python's AST and produces a readable derivation.
Supported: +, -, *, /, **, parentheses, integers/decimals.
"""
import ast
import operator

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_SYMBOLS = {
    ast.Add: "+", ast.Sub: "-", ast.Mult: "×",
    ast.Div: "÷", ast.Pow: "^",
}


def _fmt(x):
    return f"{x:.12g}" if isinstance(x, float) else str(x)


class _StepEvaluator(ast.NodeVisitor):
    def __init__(self):
        self.steps = []

    def evaluate(self, expr: str):
        tree = ast.parse(expr, mode="eval")
        val = self.visit(tree.body)
        return val, self.steps

    def visit_Constant(self, node):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Only numbers are allowed.")

    # Python <3.8 fallback
    visit_Num = lambda self, n: n.n  # noqa: E731

    def visit_UnaryOp(self, node):
        if type(node.op) not in _OPS:
            raise ValueError("Unsupported unary operator.")
        val = self.visit(node.operand)
        res = _OPS[type(node.op)](val)
        self.steps.append(f"Apply {type(node.op).__name__} to {_fmt(val)} → {_fmt(res)}")
        return res

    def visit_BinOp(self, node):
        if type(node.op) not in _OPS:
            raise ValueError("Unsupported operator.")
        left = self.visit(node.left)
        right = self.visit(node.right)
        res = _OPS[type(node.op)](left, right)
        sym = _SYMBOLS.get(type(node.op), "?")
        self.steps.append(f"{_fmt(left)} {sym} {_fmt(right)} = {_fmt(res)}")
        return res

    def generic_visit(self, node):
        raise ValueError("Only arithmetic expressions are supported.")


def calculate_with_steps(expression: str):
    """Return (result, list_of_step_strings) for the given math expression."""
    expression = expression.strip()
    if not expression:
        raise ValueError("Empty expression.")
    evaluator = _StepEvaluator()
    return evaluator.evaluate(expression)
