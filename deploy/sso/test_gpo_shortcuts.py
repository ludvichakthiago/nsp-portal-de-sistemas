"""Regressões de autorização e precedência dos atalhos de GPO."""
import base64
import unittest
from unittest.mock import patch
import gpo_shortcuts as g


class GpoShortcutsTests(unittest.TestCase):
    def setUp(self):
        self.sids = {"S-1-5-11", "S-1-5-21-1"}
        self.context = {"dn": "CN=Pessoa,OU=Equipe,DC=example,DC=test", "sids": self.sids}

    def policy(self, identifier="p", shortcuts=None):
        return {
            "id": identifier,
            "permissions": [{"sid": "S-1-5-11", "read": True, "apply": True, "deny": False}],
            "shortcuts": shortcuts or [],
        }

    def shortcut(self, title="Sistema", action="U", url="https://service-d3813a.example.test/"):
        return {"title": title, "action": action, "url": url, "path": "%DesktopDir%/Sistema", "filters": []}

    def scope(self, dn, identifiers, block=False, enforced=False):
        return {"dn": dn, "block": block, "links": [
            {"id": identifier, "options": 2 if enforced else 0} for identifier in identifiers
        ]}

    def test_portal_card_is_hidden_without_hiding_other_services(self):
        for title, url in [("Sistemas - NSP", "http://portal.example.test:8083"),
                           ("Portal", "http://192.0.2.40:8083/home.html")]:
            self.assertTrue(g.is_portal_shortcut({"title": title, "url": url}))
        self.assertFalse(g.is_portal_shortcut({"title": "Monitoramento", "url": "http://192.0.2.40:8081/"}))
        catalog = {"policies": [self.policy(shortcuts=[self.shortcut("Sistemas - NSP", url="http://portal.example.test:8083/")])],
                   "scopes": [self.scope("OU=Equipe,DC=example,DC=test", ["p"])]}
        self.assertEqual(g.resolve_shortcuts(self.context, catalog), [])

    def test_sid_and_folded_ldif(self):
        raw = bytes.fromhex("01010000000000050b000000")
        encoded = base64.b64encode(raw)
        records = g.ldap_records(b"dn:: Q049UGVzc29h\nobjectSid:: " + encoded[:8] + b"\n " + encoded[8:] + b"\n\n")
        self.assertEqual(records[0]["dn"], [b"CN=Pessoa"])
        self.assertEqual(g.sid_string(records[0]["objectsid"][0]), "S-1-5-11")

    def test_escaped_dn(self):
        self.assertEqual(g.parent_dn("CN=Pessoa" + chr(92) + ", Teste,OU=Equipe,DC=example,DC=test"),
                         "OU=Equipe,DC=example,DC=test")

    def test_denied_or_missing_apply_permission(self):
        policy = self.policy()
        policy["permissions"].insert(0, {"sid": "S-1-5-21-1", "read": False, "apply": True, "deny": True})
        self.assertFalse(g.can_apply(policy, self.sids))
        self.assertTrue(g.can_apply(policy, {"S-1-5-11"}))
        self.assertFalse(g.can_apply(policy, {"S-1-5-21-2"}))

    def test_security_group_filters(self):
        filters = [{"sid": "S-1-5-21-1", "negate": False, "operator": "AND"}]
        self.assertTrue(g.filters_match(filters, self.sids))
        self.assertFalse(g.filters_match(filters, {"S-1-5-11"}))
        filters.append({"sid": "S-1-5-21-1", "negate": True, "operator": "AND"})
        self.assertFalse(g.filters_match(filters, self.sids))

    def test_block_inheritance_and_enforced_parent(self):
        policies = [self.policy("parent"), self.policy("child")]
        scopes = [self.scope("DC=example,DC=test", ["parent"]),
                  self.scope("OU=Equipe,DC=example,DC=test", ["child"], block=True)]
        catalog = {"policies": policies, "scopes": scopes}
        self.assertEqual([p["id"] for p in g.applied_policies(self.context, catalog)], ["child"])
        scopes[0]["links"][0]["options"] = 2
        self.assertEqual([p["id"] for p in g.applied_policies(self.context, catalog)], ["child", "parent"])

    def test_disabled_link_and_other_ou(self):
        catalog = {"policies": [self.policy()], "scopes": [
            self.scope("OU=OutroSetor,DC=example,DC=test", ["p"]),
            self.scope("OU=Equipe,DC=example,DC=test", ["p"]),
        ]}
        catalog["scopes"][1]["links"][0]["options"] = 1
        self.assertEqual(g.applied_policies(self.context, catalog), [])

    def test_link_order_and_deleted_shortcuts(self):
        parent = self.policy("parent", [self.shortcut("Antigo")])
        child = self.policy("child", [self.shortcut("Novo")])
        catalog = {"policies": [parent, child], "scopes": [
            self.scope("DC=example,DC=test", ["parent"]),
            self.scope("OU=Equipe,DC=example,DC=test", ["child"]),
        ]}
        self.assertEqual(g.resolve_shortcuts(self.context, catalog)[0]["title"], "Novo")
        child["shortcuts"][0]["action"] = "D"
        self.assertEqual(g.resolve_shortcuts(self.context, catalog), [])

    def test_same_scope_link_priority(self):
        catalog = {"policies": [self.policy("first", [self.shortcut("Primeiro")]),
                                self.policy("second", [self.shortcut("Segundo")])],
                   "scopes": [self.scope("OU=Equipe,DC=example,DC=test", ["first", "second"])]}
        self.assertEqual(g.resolve_shortcuts(self.context, catalog)[0]["title"], "Primeiro")

    def test_static_cards_preferred_and_duplicates_removed(self):
        original = {"title": "Card TI", "url": "https://service-d3813a.example.test/"}
        imported = {"title": "GPO", "url": "https://service-d3813a.example.test/"}
        self.assertEqual(g.merge_shortcuts([original], [imported]), [original])
        self.assertEqual(g.merge_shortcuts([original], [
            {"title": "GPO", "url": "https://service-d3813a.example.test"}
        ]), [original])

    def test_ldap_disabled_account_cannot_resolve(self):
        with patch.object(g, "ldap_query", return_value=[]):
            self.assertIsNone(g.user_context("teste@example.test", {}))

    def test_missing_groups_fail_closed(self):
        records = [{"dn": [b"CN=Pessoa,DC=example,DC=test"]}]
        sid = bytes.fromhex("01010000000000050b000000")
        with patch.object(g, "ldap_query", side_effect=[records, [{"objectsid": [sid]}]]):
            with self.assertRaises(ValueError):
                g.user_context("teste@example.test", {})


if __name__ == "__main__":
    unittest.main()
