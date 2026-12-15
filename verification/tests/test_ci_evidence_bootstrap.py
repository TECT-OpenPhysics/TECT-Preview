"""The existing exact-byte hydration must precede fresh-checkout evidence gates."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'verification/scripts'))
import pages_artifact as pages


class EvidenceBootstrapOrder(unittest.TestCase):
    def test_both_workflows_restore_before_any_evidence_consumer(self):
        command = 'python -X utf8 verification/scripts/portable_evidence.py --restore'
        for name, consumer in (('pages.yml', 'Verify tracked publication snapshot'),
                               ('verify.yml', 'Lint claim ledger')):
            with self.subTest(workflow=name):
                text = (ROOT/'.github/workflows'/name).read_text(encoding='utf-8')
                self.assertEqual(text.count(command), 1)
                self.assertLess(text.index(command), text.index(consumer))
                self.assertLess(text.index('actions/setup-python'), text.index(command))
                self.assertIn('fetch-depth: 0', text)
                self.assertIn('verification/scripts/release_check.py', text)


@patch.dict(os.environ, GITHUB_REPOSITORY='owner/repo', GITHUB_RUN_ID='71',
            GITHUB_RUN_ATTEMPT='2')
class PagesArtifact(unittest.TestCase):
    name = 'github-pages-71-2'
    row = dict(name=name, id=27, expired=False, size_in_bytes=128)
    empty = dict(total_count=0, artifacts=[])

    def test_workflow_passes_build_identity_even_on_deploy_only_retry(self):
        text = (ROOT/'.github/workflows/pages.yml').read_text(encoding='utf-8')
        build, deploy = text.split('\n  deploy:\n')
        self.assertIn('github-pages-${{ github.run_id }}-${{ github.run_attempt }}', build)
        self.assertIn('name: ${{ env.PAGES_ARTIFACT }}', build)
        self.assertIn('PAGES_ARTIFACT_ID: ${{ steps.upload.outputs.artifact_id }}', build)
        self.assertIn('artifact_name: ${{ steps.ready.outputs.artifact_name }}', build)
        self.assertLess(build.index('release_check.py'), build.index('upload-pages-artifact@'))
        self.assertLess(build.index('upload-pages-artifact@'), build.index('pages_artifact.py --confirm'))
        self.assertIn('needs: build', deploy)
        self.assertIn('artifact_name: ${{ needs.build.outputs.artifact_name }}', deploy)
        self.assertNotIn('run_attempt', deploy)
        self.assertNotIn('upload-pages-artifact', deploy)
        self.assertNotIn('pages: write', build)
        self.assertEqual(text.count('actions/deploy-pages@'), 1)

    def test_late_visibility_only_retries_lookup(self):
        fetch = Mock(side_effect=[self.empty, self.empty, dict(total_count=1, artifacts=[self.row])])
        pause = Mock()
        self.assertEqual(pages.confirm(self.name, '27', fetch=fetch, pause=pause), self.name)
        self.assertEqual(fetch.call_count, 3)
        self.assertEqual(pause.call_count, 2)
        fetch.assert_called_with('repos/owner/repo/actions/runs/71/artifacts?name=' + self.name)

    def test_persistent_absence_is_bounded(self):
        fetch = Mock(return_value=self.empty)
        pause = Mock()
        with self.assertRaises(TimeoutError):
            pages.confirm(self.name, '27', fetch=fetch, pause=pause)
        self.assertEqual(fetch.call_count, 6)
        self.assertEqual(sum(c.args[0] for c in pause.call_args_list), 31)

    def test_never_pick_the_latest_or_ignore_bad_metadata(self):
        for rows in ([self.row, dict(self.row, id=28)], [dict(self.row, expired=True)],
                     [dict(self.row, name='github-pages-71-1')], [dict(self.row, id=12)],
                     [dict(self.row, size_in_bytes=0)]):
            with self.subTest(rows=rows):
                fetch = Mock(return_value=dict(total_count=len(rows), artifacts=rows))
                with self.assertRaises(ValueError):
                    pages.confirm(self.name, '27', fetch=fetch)
                fetch.assert_called_once()

    def test_no_fallback_on_invalid_identity_or_api_failure(self):
        fetch = Mock(side_effect=PermissionError)
        for name, uid in [('github-pages-71-1', '27'), ('github-pages-72-2', '27'),
                          ('github-pages', '27'), (self.name, '')]:
            with self.assertRaises(ValueError):
                pages.confirm(name, uid, fetch=fetch)
        fetch.assert_not_called()
        with self.assertRaises(PermissionError):
            pages.confirm(self.name, '27', fetch=fetch)
        fetch.assert_called_once()


if __name__ == '__main__':
    unittest.main()
