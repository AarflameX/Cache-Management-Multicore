import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from parse_stats import PREFIX, RUBY_PREFETCH_COUNTERS, parse_run
from scripts.compare_ruby_prefetch import ratio
from scripts.staged_workload import BASELINE_CONFIG, PREFETCH_CONFIG, measured_config
from tests.test_parse_stats import block

ROOT = Path(__file__).resolve().parents[1]


class PrefetchTests(unittest.TestCase):
    def test_config_has_one_change_from_frozen_control(self):
        off = (ROOT / BASELINE_CONFIG).read_bytes()
        self.assertEqual(hashlib.sha256(off).hexdigest(),
                         'ad501413c4d1c2920ea452c2a8f2bf284232bef3f4ec68b10927e7b2b51b2cad')
        on = (ROOT / PREFETCH_CONFIG).read_bytes()
        switch = b'            controller.enable_prefetch = True\n'
        self.assertEqual(on.count(switch), 1)
        self.assertEqual(on.replace(switch, b''), off)

    def test_legacy_metadata_and_named_configs(self):
        self.assertEqual(measured_config({}), BASELINE_CONFIG)
        self.assertEqual(measured_config({'config_script': PREFETCH_CONFIG}), PREFETCH_CONFIG)
        with self.assertRaises(ValueError):
            measured_config({'config_script': '../other.py'})

    def test_runner_selects_a_distinct_profile_and_namespace(self):
        cmd = [str(ROOT/'run_experiment.sh'), '--dry-run', '--conf', str(ROOT/'experiments_sizing_s2.conf'),
               '--filter', '^FFT$', '--cores', '4']
        for flags, config, variant in [([], BASELINE_CONFIG, 'baseline'),
                                       (['--ruby-prefetch'], PREFETCH_CONFIG, 'ruby-prefetch')]:
            text = subprocess.check_output(cmd + flags, text=True)
            self.assertIn(config, text)
            self.assertIn('/' + variant + '/splash4_FFT_c4', text)
        invalid = subprocess.run(cmd + ['--ruby-prefetch','--variant','baseline'], capture_output=True)
        self.assertNotEqual(invalid.returncode, 0)

    def parse(self, first):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run/'run.json').write_text(json.dumps(dict(suite='splash4', benchmark='FFT', cores=2,
                                                         variant='test', roi=1)))
            with (run/'stats.txt').open('w') as f:
                for values in (first, {}):
                    print('Begin Simulation Statistics', file=f)
                    for name, value in values.items():
                        print(name, value, file=f)
                    print('End Simulation Statistics', file=f)
            return parse_run(run, ruby_prefetch_stats=True)

    def complete_block(self):
        stats = block()
        for core in range(2):
            l1 = PREFIX + f'l1_controllers{core}.'
            for i, key in enumerate(RUBY_PREFETCH_COUNTERS, 1):
                stats[l1 + 'prefetcher.RubyPrefetcher.' + key] = i + core
            for k in ('hits', 'misses'):
                stats[l1+'L1Icache.m_demand_'+k] = 2
        stats[PREFIX + 'L1Cache_Controller.NP.Load::total'] = 7
        return stats

    def test_roi_counts_filters_and_coherent_issues(self):
        stats = self.complete_block()
        controller = PREFIX + 'L1Cache_Controller.'
        for k, v in [('NP.PF_Load', 3), ('I.PF_Load', 1), ('M.PF_Load', 4), ('PF_Load', 8),
                     ('M.PF_L1_Replacement', 5), ('I.PF_L1_Replacement', 9)]:
            stats[controller + k + '::total'] = v
        row = self.parse(stats)
        self.assertEqual(row['numPrefetchRequested'], 7)
        self.assertEqual(row['numHits'], 9)
        self.assertEqual(row['PF_Load_issued'], 4)
        self.assertEqual(row['PF_Ifetch_issued'], 0)
        self.assertEqual(row['PF_valid_line_replacements'], 5)
        self.assertEqual(row['L1I_misses'], 4)

    def test_missing_scalar_or_transition_profile_fails(self):
        for key in ('l1_controllers1.prefetcher.RubyPrefetcher.numPartialHits',
                    'L1Cache_Controller.NP.Load::total'):
            stats = self.complete_block()
            del stats[PREFIX + key]
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'missing'):
                self.parse(stats)

    def test_ratio_handles_no_requests_and_negative_net_coverage(self):
        self.assertIsNone(ratio(0, 0))
        self.assertEqual(ratio(-2, 8), -.25)
