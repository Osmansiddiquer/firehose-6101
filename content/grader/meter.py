"""Count the work a student's program does, without using a clock.

The program is parsed and rebuilt with small counting calls added: one step for
every function call and loop pass, plus the hidden cost of operations that walk
a whole collection (slices, `in` on a list, copies, set unions, and so on).
The result is the same on every computer, so slow laptops are not penalized.
"""
import ast
import math
import traceback

LINEAR_BUILTINS = {
    list, tuple, set, frozenset, dict, sorted, sum, max, min, any, all, bytes,
}
LINEAR_METHODS = {
    "insert", "remove", "index", "count", "copy", "extend", "join", "union",
    "difference", "intersection", "symmetric_difference", "update", "reverse",
    "sort", "issubset", "issuperset", "replace", "split", "find",
}
SIZED = (list, tuple, set, frozenset, dict, str, bytes)
UNWRAPPED = {"super", "locals", "globals", "vars", "dir", "eval", "exec"}


class TooMuchWork(BaseException):
    """Raised when a program passes its work limit. Not an Exception, so an
    `except Exception` in student code cannot swallow it."""


def size(obj):
    return len(obj) if isinstance(obj, SIZED) else 0


class Meter:
    def __init__(self):
        self.cost = 0
        self.limit = math.inf

    def add(self, amount=1):
        self.cost += amount
        if self.cost > self.limit:
            raise TooMuchWork
        return True

    def binop(self, left, right, func):
        out = func(left, right)
        if isinstance(left, SIZED) or isinstance(right, SIZED):
            self.add(size(left) + size(right))
        return out

    def augmented(self, target, value):
        self.add(size(value))
        if isinstance(target, (tuple, str, bytes, frozenset)):
            self.add(size(target))
        return value

    def contains(self, item, container, negate):
        if isinstance(container, (list, tuple, str)):
            self.add(size(container))
        return (item not in container) if negate else (item in container)

    def sliced(self, result):
        self.add(size(result))
        return result

    def call(self, func, *args, **kwargs):
        self.add()
        try:
            linear = func in LINEAR_BUILTINS
        except TypeError:
            linear = False
        if linear:
            self.add(sum(size(a) for a in args))
        else:
            owner = getattr(func, "__self__", None)
            if isinstance(owner, SIZED):
                name = getattr(func, "__name__", "")
                if name in LINEAR_METHODS:
                    before = 0 if name in ("extend", "update") else size(owner)
                    self.add(before + sum(size(a) for a in args))
                elif name == "pop" and isinstance(owner, list) and args:
                    index = args[0]
                    if isinstance(index, int):
                        self.add(len(owner) - index if index >= 0 else -index)
        return func(*args, **kwargs)


class Instrument(ast.NodeTransformer):
    @staticmethod
    def hook(name, *args, keywords=()):
        func = ast.Attribute(ast.Name("__meter__", ast.Load()), name, ast.Load())
        return ast.Call(func, list(args), list(keywords))

    def tick(self):
        return ast.Expr(self.hook("add"))

    def visit_function(self, node):
        self.generic_visit(node)
        node.body.insert(1 if ast.get_docstring(node) is not None else 0, self.tick())
        return node

    visit_FunctionDef = visit_AsyncFunctionDef = visit_function

    def visit_Lambda(self, node):
        self.generic_visit(node)
        node.body = ast.BoolOp(ast.And(), [self.hook("add"), node.body])
        return node

    def visit_loop(self, node):
        self.generic_visit(node)
        node.body.insert(0, self.tick())
        return node

    visit_For = visit_While = visit_loop

    def visit_comprehension(self, node):
        self.generic_visit(node)
        node.ifs.insert(0, self.hook("add"))
        return node

    def visit_BinOp(self, node):
        self.generic_visit(node)
        if not isinstance(node.op, (ast.Add, ast.BitOr, ast.BitAnd, ast.Sub, ast.BitXor, ast.Mult)):
            return node
        names = [ast.arg("a"), ast.arg("b")]
        func = ast.Lambda(
            ast.arguments([], names, None, [], [], None, []),
            ast.BinOp(ast.Name("a", ast.Load()), node.op, ast.Name("b", ast.Load())),
        )
        return self.hook("binop", node.left, node.right, func)

    def visit_AugAssign(self, node):
        self.generic_visit(node)
        if isinstance(node.target, ast.Name):
            current = ast.Name(node.target.id, ast.Load())
        else:
            current = ast.Constant(None)
        node.value = self.hook("augmented", current, node.value)
        return node

    def visit_Compare(self, node):
        self.generic_visit(node)
        if len(node.ops) == 1 and isinstance(node.ops[0], (ast.In, ast.NotIn)):
            negate = ast.Constant(isinstance(node.ops[0], ast.NotIn))
            return self.hook("contains", node.left, node.comparators[0], negate)
        return node

    def visit_Subscript(self, node):
        self.generic_visit(node)
        if isinstance(node.ctx, ast.Load) and isinstance(node.slice, ast.Slice):
            return self.hook("sliced", node)
        return node

    def visit_Call(self, node):
        self.generic_visit(node)
        if isinstance(node.func, ast.Name) and node.func.id in UNWRAPPED:
            return node
        return self.hook("call", node.func, *node.args, keywords=node.keywords)

    def visit_MatchValue(self, node):
        return node  # patterns must stay plain constants

    visit_MatchClass = visit_MatchValue


def compile_metered(source, filename="your_code.py"):
    tree = Instrument().visit(ast.parse(source, filename))
    return compile(ast.fix_missing_locations(tree), filename, "exec")


def measure(meter, func, limit=math.inf):
    """Run func() and return (result, cost)."""
    start, old = meter.cost, meter.limit
    meter.limit = start + limit
    try:
        return func(), meter.cost - start
    finally:
        meter.limit = old


def explain_error(err, filename="your_code.py"):
    """Describe an error in one or two lines, pointing at the student's own code."""
    if isinstance(err, TooMuchWork):
        return "Stopped: your code passed the work limit. It may be stuck in a loop, or repeating a lot of work."
    if isinstance(err, RecursionError):
        return "RecursionError: a function kept calling itself. Check that every call moves toward a base case."
    lines = [f.lineno for f in traceback.extract_tb(err.__traceback__) if f.filename == filename]
    if isinstance(err, SyntaxError) and err.lineno:
        lines = [err.lineno]
    if isinstance(err, NotImplementedError) and lines and not str(err):
        return f"This part is not written yet (line {lines[-1]})."
    where = f" (line {lines[-1]})" if lines else ""
    message = err.msg if isinstance(err, SyntaxError) else str(err)
    return f"{type(err).__name__}{where}: {message}"
