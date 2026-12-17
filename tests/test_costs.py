from decimal import Decimal as D
from pathlib import Path
import unittest
from contextlib import redirect_stdout
from io import StringIO

from finops.estimate import estimate, read, report


class Costs(unittest.TestCase):
    def setUp(self):
        self.cfg = read(Path(__file__).resolve().parents[1] / 'finops/junior.json')

    def test_published_examples(self):
        totals = {k: round(sum(estimate(self.cfg, v)), 2)
                  for k, v in self.cfg['scenarios'].items()}
        self.assertEqual(totals, {'Idle': D('0.40'), 'Chat rehearsal': D('1.77'),
                                  'Web voice': D('9.03'), 'Showcase month': D('45.29')})

    def test_minimum_per_session(self):
        parts = estimate(self.cfg, dict(runs=6, voice_seconds=1, sync_seconds=1))
        self.assertEqual(round(parts[0], 6), D('0.039'))
        self.assertEqual(parts[1], D('0.06'))

    def test_no_sync_and_monthly_tasks(self):
        parts = estimate(self.cfg, dict(runs=10, messages=2, tasks=3))
        self.assertEqual(parts[:3], (D('0.20'), 0, D('0.21')))

    def test_query_allowance(self):
        self.cfg['per_run']['query_gb'] = D('0.015')
        included = estimate(self.cfg, dict(runs=1, messages=1))[3]
        self.cfg['per_run']['query_gb'] = D('0.115')
        self.assertEqual(estimate(self.cfg, dict(runs=1, messages=1))[3] - included, D('0.0005'))

    def test_optional_budget(self):
        self.assertIsNone(self.cfg['monthly_budget_usd'])
        self.cfg['monthly_budget_usd'] = 10
        output = StringIO()
        with redirect_stdout(output):
            report(self.cfg)
        flagged = [row for row in output.getvalue().splitlines() if 'AT/OVER' in row]
        self.assertEqual(len(flagged), 1)
        self.assertTrue(flagged[0].startswith('Showcase month'))

    def test_invalid_usage(self):
        for values in [dict(runs=-1), dict(runs=1, tasks=1),
                       dict(runs=1, messages=5, voice_seconds=10),
                       dict(runs=1, messages=4, task=1), dict(runs=0, tasks=1)]:
            with self.assertRaises(ValueError):
                estimate(self.cfg, values)
