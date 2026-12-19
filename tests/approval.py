import sys
import unittest
sys.path.insert(0, '.')
from build.approval import approve

SHA = 'ab' * 20
OWNER = 'CGC0526'
MAIN = 'refs/heads/main'


class TestApproval(unittest.TestCase):
    def test_accept(self):
        for value in (SHA, SHA.upper(), ' \n' + SHA + '\u3000'):
            self.assertEqual(approve(OWNER, OWNER, MAIN, SHA, value), SHA)

    def test_reject(self):
        for value in ('', ' ', SHA[:7], 'f' * 40, SHA + '0', SHA + '\nsha=x',
                      'z' * 40, SHA[:20] + ' ' + SHA[20:], SHA + '\u200b'):
            with self.assertRaises(ValueError):
                approve(OWNER, OWNER, MAIN, SHA, value)
        for args in [('other', OWNER, MAIN), (OWNER, 'other', MAIN),
                     (OWNER, OWNER, 'refs/tags/main'), (OWNER, OWNER, 'refs/heads/test')]:
            with self.assertRaises(ValueError):
                approve(*args, SHA, SHA)


if __name__ == '__main__':
    unittest.main()
