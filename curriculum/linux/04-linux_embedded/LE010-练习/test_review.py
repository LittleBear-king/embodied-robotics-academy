import copy
import hashlib
import unittest

from review import audit, load_bundle, load_json


class BaselineTest(unittest.TestCase):
    def setUp(self):
        board, manifest, files = load_bundle()
        self.board = copy.deepcopy(board)
        self.manifest = copy.deepcopy(manifest)
        self.files = dict(files)

    def check(self):
        return audit(self.board, self.manifest, self.files)

    def test_expected_handoff(self):
        self.assertEqual(self.check(), ())

    def test_similar_board_revision_is_not_same(self):
        self.manifest['board']['revision'] = 'B'
        self.assertIn('board mismatch', self.check())

    def test_changed_bytes_in_each_role(self):
        for role, data in self.files.copy().items():
            with self.subTest(role=role):
                self.files[role] = data + b'changed'
                self.assertIn(f'{role}: bytes mismatch', self.check())
                self.files[role] = data

    def test_rehash_does_not_override_frozen_reference(self):
        config = self.files['config'] + b'changed'
        self.files['config'] = config
        self.manifest['sha256']['config'] = hashlib.sha256(config).hexdigest()
        self.assertEqual(self.check(), ('config: reference mismatch',))

    def test_boundary_and_handoff(self):
        self.manifest['scope'] = 'deploy'
        self.manifest['handoff']['open_checks'] = []
        self.assertEqual(self.check(), ('scope mismatch', 'handoff mismatch'))

    def test_unknown_artifact_alias_and_duplicate_json(self):
        self.manifest['sha256']['../other'] = '0' * 64
        self.assertEqual(self.check(), ('digest roles mismatch',))
        with self.assertRaises(ValueError):
            load_json('{"schema": 1, "schema": 2}')
