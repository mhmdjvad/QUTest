# Domain integration contract

The parser and interpreter contracts are pending. The interpreter owns AST nodes,
expression evaluation, scope creation and dispatch. Construct `TestDomain` with
`execute_body(body, scope)`, `evaluate(expression, scope)`, `new_scope(parent)`
and `bind_input(scope, name, value)`. Dispatch TEST to `test(name, body)`, INPUT
to `input(name, expression, scope)`, EXPECT to `expect(expression, scope)`, and
RUN to `run(name, scope)` in source order. Display each returned result's name
and status. Scope creation must isolate test-local bindings while permitting the
interpreter's normal access to outer definitions. Exceptions propagate to the CLI.
A test with no EXPECT passes vacuously. Multiple EXPECTs all execute and any
false value makes the result FAIL. A runtime error is not a test failure.

The existing CLI remains a lexer CLI until the real parser and interpreter are
available. The example files are integration fixtures and cannot yet be executed.
