import unittest

from deps import analyze, load


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.sample = load()

    def audit(self, name):
        return analyze(self.sample, name)

    def test_sharing_not_cycle(self):
        self.assertEqual(self.audit('sampler')['cycles'], [])
        self.assertEqual(len(self.audit('sampler')['edges']), 5)

    def test_wrong_round_and_explicit_not_ready(self):
        states = [r[-1] for r in self.audit('sampler')['edges']]
        self.assertEqual(states, ['ready', 'unobserved', 'not-ready', 'ready', 'ready'])

    def test_missing_provider_and_empty_scope(self):
        self.assertEqual(self.audit('gallery')['edges'][0][-1], 'undeclared-provider')
        self.assertFalse(self.audit('rail')['all_edges_observed_ready'])

    def test_cycle_not_including_path_to_cycle(self):
        self.assertEqual(self.audit('panel')['cycles'], [['ring-a', 'ring-b', 'ring-a']])

    def test_ambiguous_observation(self):
        self.sample['observations'].append(self.sample['observations'][0][:])
        self.assertEqual(self.audit('sampler')['edges'][0][-1], 'ambiguous')

    def test_all_edges_ready_not_whole_device(self):
        self.sample['observations'][1][1] = 'trial-a'
        self.sample['observations'][2][-1] = 'ready'
        self.assertTrue(self.audit('sampler')['all_edges_observed_ready'])

    def test_cycle_blocks_even_all_ready(self):
        self.sample['observations'] += [['demo-3', 'trial-a', *e, 'ready']
                                        for e in self.sample['edges'][-3:]]
        self.assertFalse(self.audit('panel')['all_edges_observed_ready'])
