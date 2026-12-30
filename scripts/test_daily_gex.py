import csv
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from build_daily_gex import NY, summarize


class DailyGexTest(unittest.TestCase):
    session = date(2026, 11, 11)
    next_morning = datetime(2026, 11, 12, 9, tzinfo=NY)
    headers = ['OptionSymbol', 'Type', 'DataDate', 'Expiration', 'Strike',
               'UnderlyingPrice', 'OpenInterest', 'Volume', 'Gamma', 'IVMean']

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.write('SPX')
        self.write('SPXW')

    def write(self, root, *, stamp='11/11/2026 16:00', gamma=.002, duplicate=False):
        with (self.path / f'L3_{root}_20261111.csv').open('w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(self.headers)
            call = [f'{root}261120C07624000', 'call', stamp, '11/20/2026', 7624, 7625, 10, 3, gamma, .2]
            writer.writerow(call)
            writer.writerow([f'{root}261111P07630000', 'put', stamp, '11/11/2026', 7630, 7625, 7, 5, .001, .2])
            if duplicate:
                writer.writerow(call)

    def test_daily_and_strike_exposure_have_distinct_eligibility(self):
        report = summarize(self.path, self.session, self.next_morning)
        self.assertEqual(report['daily_count'], 2)  # Same-day puts are excluded from daily GEX.
        self.assertEqual(report['daily_gex_000s'], round(2 * .002 * 10 * 100 * 7625 / 1000))
        self.assertEqual(report['key_gamma'], 7620)  # An exact 7624 strike is bucketed only for Key Gamma.
        call, put = report['strikes']
        self.assertEqual(call[:7], [7624, 2, 0, 20, 0, 6, 0])
        self.assertEqual(call[7:9], [.002, None])
        self.assertAlmostEqual(put[-1], -2 * .001 * 7 * 100 * 7625)

    def test_missing_partner_is_rejected(self):
        (self.path / 'L3_SPXW_20261111.csv').unlink()
        with self.assertRaises(FileNotFoundError):
            summarize(self.path, self.session, self.next_morning)

    def test_duplicate_nonfinite_or_mismatched_date_is_rejected(self):
        for override in ({'duplicate': True}, {'gamma': 'nan'}, {'stamp': '11/10/2026 16:00'}):
            with self.subTest(override=override), self.assertRaisesRegex(ValueError, 'invalid L3 record'):
                self.write('SPXW', **override)
                summarize(self.path, self.session, self.next_morning)

    def test_mismatched_snapshot_times_are_rejected(self):
        self.write('SPXW', stamp='11/11/2026 15:59')
        with self.assertRaisesRegex(ValueError, 'share one source timestamp'):
            summarize(self.path, self.session, self.next_morning)

    def test_same_day_before_close_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'completed session'):
            summarize(self.path, self.session, datetime(2026, 11, 11, 15, 59, tzinfo=NY))
