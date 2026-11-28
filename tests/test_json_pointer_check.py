import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from json_pointer_check import parse_pointer, resolve, audit_text

ROOT = Path(__file__).resolve().parents[1]
DOC = {'a/b': {'~key': ['first', {'private': 'TOP-SECRET'}]}, '': 7}

class JsonPointerTests(unittest.TestCase):
    def test_root_pointer(self):
        self.assertEqual(parse_pointer(''), [])
        self.assertIs(resolve(DOC, []), DOC)

    def test_slash_and_tilde_escapes(self):
        self.assertEqual(parse_pointer('/a~1b/~0key/1'), ['a/b', '~key', '1'])
        self.assertEqual(resolve(DOC, parse_pointer('/a~1b/~0key/0')), 'first')

    def test_invalid_pointer_start_and_escape(self):
        for p in ['abc', '/bad~', '/bad~2']:
            with self.assertRaises(ValueError): parse_pointer(p)

    def test_array_index_rules(self):
        for p in ['/a~1b/~0key/01', '/a~1b/~0key/-', '/a~1b/~0key/9']:
            self.assertEqual(audit_text(json.dumps(DOC), [p]).pointers[0].code, 'target_not_found')

    def test_missing_member_and_scalar_traversal(self):
        r = audit_text(json.dumps(DOC), ['/missing', '/a~1b/no/leaf'])
        self.assertEqual([p.code for p in r.pointers], ['target_not_found', 'target_not_found'])

    def test_empty_object_key(self):
        self.assertTrue(audit_text(json.dumps(DOC), ['/']).pointers[0].resolved)

    def test_type_only_results_do_not_disclose_values(self):
        r = audit_text(json.dumps(DOC), ['/a~1b/~0key/1/private'])
        self.assertEqual(r.pointers[0].target_type, 'string')
        self.assertNotIn('TOP-SECRET', json.dumps(r.__dict__, default=lambda x: x.__dict__))

    def test_duplicate_keys_and_invalid_json_rejected(self):
        self.assertFalse(audit_text('{"x":1,"x":2}', ['/x']).document_valid)
        self.assertFalse(audit_text('{bad', ['/x']).document_valid)

    def test_cli_exit_codes_and_no_values(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'data.json'; p.write_text('{"secret":"CLI-SECRET"}', encoding='utf-8')
            good = subprocess.run([sys.executable, str(ROOT / 'json_pointer_check.py'), str(p), '/secret'], capture_output=True, text=True, errors='replace')
            bad = subprocess.run([sys.executable, str(ROOT / 'json_pointer_check.py'), str(p), '/missing'], capture_output=True, text=True, errors='replace')
            self.assertEqual((good.returncode, bad.returncode), (0, 1))
            self.assertNotIn('CLI-SECRET', good.stdout)

if __name__ == '__main__':
    unittest.main()
