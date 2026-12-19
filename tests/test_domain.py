import unittest
from src.domain import TestDomain, DuplicateTestError, UnknownTestError


class DomainTests(unittest.TestCase):
    def setUp(self):
        self.domain = TestDomain(self.execute, lambda expr, scope: expr(scope),
                                 lambda parent: dict(parent), lambda scope, name, value: scope.__setitem__(name, value))

    def execute(self, body, scope):
        for command, args in body:
            getattr(self.domain, command)(*args, scope)

    def test_pass_fail_and_isolation(self):
        body = [('input', ('x', lambda s: s['x'] + 1)),
                ('expect', (lambda s: s['x'] == 2,)),
                ('expect', (lambda s: False,))]
        self.domain.test('fail', body)
        self.domain.test('pass', [('expect', (lambda s: s['x'] == 1,))])
        outer = {'x': 1}
        self.assertEqual(self.domain.run('fail', outer).status, 'FAIL')
        self.assertEqual(self.domain.run('pass', outer).status, 'PASS')
        self.assertEqual(outer, {'x': 1})
        self.assertEqual(self.domain.run('fail', outer).status, 'FAIL')

    def test_definition_order_and_duplicate(self):
        with self.assertRaises(UnknownTestError): self.domain.run('a', {})
        self.domain.test('a', [])
        with self.assertRaises(DuplicateTestError): self.domain.test('a', [])

    def test_context_and_boolean(self):
        with self.assertRaises(RuntimeError): self.domain.input('x', lambda s: 1, {})
        with self.assertRaises(RuntimeError): self.domain.expect(lambda s: True, {})
        self.domain.test('bad', [('expect', (lambda s: 1,))])
        with self.assertRaises(TypeError): self.domain.run('bad', {})
        self.assertEqual(self.domain.results, [])
        with self.assertRaises(RuntimeError): self.domain.expect(lambda s: True, {})


if __name__ == '__main__': unittest.main()
