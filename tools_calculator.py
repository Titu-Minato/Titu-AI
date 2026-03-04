
"""
Step-by-step calculator for Titu.
Safely parses arithmetic and produces a human-readable derivation.
Supported: +, -, *, /, **, parentheses, integers/decimals.
"""
import ast
import operator

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    # Unary
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

def _format_num(x):
    if isinstance(x, float):
        # Trim trailing zeros
        s = f"{x:.12g}"
        return s
    return str(x)

class StepEvaluator(ast.NodeVisitor):
    def __init__(self):
        self.steps = []

    def evaluate(self, expr: str):
        tree = ast.parse(expr, mode='eval')
        val = self.visit(tree.body)
        return val, self.steps

    def visit_Num(self, node):  # Py<3.8 compatibility
        return node.n

    def visit_Constant(self, node):  # Py3.8+
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Only numbers are allowed.")

    def visit_UnaryOp(self, node: ast.UnaryOp):
        if type(node.op) not in OPS:
            raise ValueError("Unsupported unary operator.")
        val = self.visit(node.operand)
        res = OPS[type(node.op)](val)
        self.steps.append(f"Apply unary {type(node.op).__name__} to {_format_num(val)} = {_format_num(res)}")
        return res

    def visit_BinOp(self, node: ast.BinOp):
        if type(node.op) not in OPS:
            raise ValueError("Unsupported operator.")
        left = self.visit(node.left)
        right = self.visit(node.right)
        op_name = type(node.op).__name__
        res = OPS[type(node.op)](left, right)
        symbol = {ast.Add:"+", ast.Sub:"-", ast.Mult:"*", ast.Div:"/", ast.Pow:"**"}[type(node.op)]
        self.steps.append(f"{_format_num(left)} {symbol} {_format_num(right)} = {_format_num(res)}")
        return res

    def generic_visit(self, node):
        raise ValueError("Only arithmetic expressions are supported.")

def calculate_with_steps(expression: str):
    expression = expression.strip()
    if not expression:
        raise ValueError("Empty expression.")
    evaluator = StepEvaluator()
    result, steps = evaluator.evaluate(expression)
    return result, steps
