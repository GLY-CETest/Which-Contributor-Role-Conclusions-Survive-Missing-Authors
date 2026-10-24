"""Result-checker regression using copied retained reports, never a graph replay."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / 'verification' / 'check_paper_results.py'
OBSERVED = ROOT / 'observed_run'


class ResultCheckerModes(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='role-result-check-')
        self.addCleanup(self.temporary.cleanup)
        self.run = Path(self.temporary.name)
        bindings = json.loads((ROOT / 'verification/PAPER_RESULT_CHECK.json').read_text())
        for relative in bindings['source_sha256']:
            destination = self.run / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(OBSERVED / relative, destination)

    def modify(self, relative, change):
        path = self.run / relative
        value = json.loads(path.read_text())
        change(value)
        path.write_text(json.dumps(value), encoding='utf-8')

    def no_figures(self):
        def change(report):
            report['steps'] = report['steps'][:-1]
            report['steps'][0]['command'].remove('--figures')
        self.modify('REPORT.json', change)
        (self.run / 'figures/output/FIGURE_DATA.json').unlink()

    def check(self, *, succeeds, expected_error=None):
        process = subprocess.run(
            [sys.executable, '-B', str(CHECKER), '--run', str(self.run)],
            capture_output=True, text=True,
        )
        if succeeds:
            self.assertEqual(process.returncode, 0, process.stderr)
            return json.loads(process.stdout)
        self.assertNotEqual(process.returncode, 0, process.stdout)
        if expected_error:
            self.assertIn(expected_error, process.stderr)

    def test_recorded_twenty_stage_figures_mode(self):
        result = self.check(succeeds=True)
        self.assertEqual((result['figures_enabled'], result['completed_stages'],
                          result['checks'], result['source_files']), (True, 20, 133, 17))

    def test_nineteen_stage_no_figures_fixture(self):
        self.no_figures()
        result = self.check(succeeds=True)
        self.assertEqual((result['figures_enabled'], result['completed_stages'],
                          result['checks'], result['source_files']), (False, 19, 128, 16))

    def test_truncated_figures_run_is_not_a_no_figures_run(self):
        self.modify('REPORT.json', lambda report: report['steps'].pop())
        self.check(succeeds=False, expected_error='20-stage completed replay')

    def test_no_figures_missing_numerical_stage_is_rejected(self):
        self.no_figures()
        self.modify('REPORT.json', lambda report: report['steps'].pop())
        self.check(succeeds=False, expected_error='19-stage completed replay')

    def test_correct_count_duplicate_stage_is_rejected(self):
        self.modify('REPORT.json', lambda report: report['steps'][2].update(
            name=report['steps'][1]['name']))
        self.check(succeeds=False, expected_error='20-stage completed replay')

    def test_wrong_stage_order_is_rejected(self):
        self.modify('REPORT.json', lambda report: report['steps'].reverse())
        self.check(succeeds=False, expected_error='stage completed replay')

    def test_failed_stage_is_rejected(self):
        self.no_figures()
        self.modify('REPORT.json', lambda report: report['steps'][5].update(exit_code=1))
        self.check(succeeds=False, expected_error='19-stage completed replay')

    def test_failed_pipeline_status_is_rejected(self):
        self.no_figures()
        self.modify('REPORT.json', lambda report: report.update(status='failed'))
        self.check(succeeds=False, expected_error='pipeline status')

    def test_missing_figure_data_is_rejected_in_figures_mode(self):
        (self.run / 'figures/output/FIGURE_DATA.json').unlink()
        self.check(succeeds=False, expected_error='FIGURE_DATA.json')

    def test_corrupted_figure_data_is_rejected_in_figures_mode(self):
        self.modify('figures/output/FIGURE_DATA.json',
                    lambda figure: figure['right_panel'].update(budget=807))
        self.check(succeeds=False, expected_error='Figure 2 sufficient budget')

    def test_no_figures_still_checks_rank_numerics(self):
        self.no_figures()
        self.modify('ranking/CURRENT_R_ADJACENT_NINE.json',
                    lambda rows: rows[0].update(current_status='unresolved'))
        self.check(succeeds=False, expected_error='Figure 2 adjacent classes R')

    def test_no_figures_still_checks_scientific_endpoints(self):
        self.no_figures()
        self.modify('remaining_rank/SUMMARY.json',
                    lambda summary: summary.update(full_domain_F_upper=-44))
        self.check(succeeds=False, expected_error='R last comparison nonsharp bracket')

    def test_missing_mode_record_is_rejected(self):
        self.modify('REPORT.json', lambda report: report['steps'][0].pop('command'))
        self.check(succeeds=False, expected_error='cannot establish figures mode')


if __name__ == '__main__':
    unittest.main()
