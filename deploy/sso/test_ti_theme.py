"""TI appearance must follow the authenticated AD group, not browser state."""
import unittest
from unittest.mock import patch
import atalhos
import gpo_shortcuts

class TiThemeTests(unittest.TestCase):
    def check_group(self, sids):
        appearance = {}
        catalog = {'groups': {'ti': 'TI-SID'}, 'policies': [], 'scopes': []}
        context = {'dn': 'CN=Pessoa,DC=example,DC=test', 'sids': set(sids)}
        with patch.object(atalhos.subprocess, 'run'), patch.object(atalhos.os.path, 'isfile', return_value=True), \
             patch.object(gpo_shortcuts, 'load_catalog', return_value=catalog), \
             patch.object(gpo_shortcuts, 'user_context', return_value=context):
            atalhos.shortcuts_for('pessoa@example.test', 'auto', appearance)
        return appearance

    def test_ti_has_black_theme(self):
        self.assertTrue(self.check_group({'TI-SID'})['blackTheme'])

    def test_other_sector_keeps_standard_theme(self):
        self.assertFalse(self.check_group({'OTHER-SID'})['blackTheme'])

    def test_invalid_identity_clears_eligibility(self):
        appearance = {'blackTheme': True}
        self.assertEqual(atalhos.shortcuts_for('invalid', 'auto', appearance), [])
        self.assertFalse(appearance['blackTheme'])

    def test_missing_ad_identity_keeps_standard_theme(self):
        appearance = {}
        with patch.object(atalhos.subprocess, 'run'), patch.object(atalhos.os.path, 'isfile', return_value=True), \
             patch.object(gpo_shortcuts, 'load_catalog', return_value={'groups': {'ti': 'TI-SID'}}), \
             patch.object(gpo_shortcuts, 'user_context', return_value=None):
            self.assertEqual(atalhos.shortcuts_for('pessoa@example.test', 'auto', appearance), [])
        self.assertFalse(appearance['blackTheme'])

if __name__ == '__main__':
    unittest.main()
