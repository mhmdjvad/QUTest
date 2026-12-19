# Interpreter integration contract

The parser produces Program, Block, TestDecl(name, body), InputDecl(name, value),
ExpectStmt(condition), and RunStmt(test_name). DomainAdapter.dispatch(node, scope)
connects these four domain statements to the existing TestDomain. The runtime owns
all ordinary statements, expressions, function calls and scopes; it must dispatch
domain statements in source order, including those nested inside a test block.

A runtime module supplied on the Python import path exposes create_runtime(). Its
object implements execute_program(program, adapter), execute_body(block, scope),
evaluate(expression, scope), new_scope(parent), and bind_input(scope, name, value).
execute_program retains the adapter for execute_body and calls adapter.dispatch
for each domain statement. A new scope isolates test-local bindings while allowing
normal access to outer definitions. Exceptions propagate to the CLI. All EXPECTs
execute, an empty set passes, and runtime errors are not test failures.

Run `python src/main.py --run --runtime MODULE examples/pass.mini`. Exit status is
0 if all RUN results pass, 1 if any fail, and 2 for execution errors. The CLI
requires a runtime explicitly: no interpreter is bundled and the test runtime is
only a contract double, not a language implementation. Without --run the existing
frontend continues to show tokens and AST. `--tests-only` runs the full suite.
