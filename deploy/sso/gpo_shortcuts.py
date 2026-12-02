"""Resolve os atalhos web das GPOs de usuário a partir de um catálogo privado."""
import base64
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

CATALOG = Path("/etc/nsp-sso/gpo-catalog.json")
AD_BASE = "DC=example,DC=test"
CONTROLLER = "ldap://dc01.example.test"


def load_catalog():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    if catalog.get("version") != 1:
        raise ValueError("Versão de catálogo inválida")
    return catalog


def ldap_records(output):
    lines = []
    for line in output.splitlines():
        if line.startswith(b" ") and lines:
            lines[-1] += line[1:]
        else:
            lines.append(line)
    records = []
    current = {}
    for line in lines + [b""]:
        if not line:
            if current:
                records.append(current)
                current = {}
            continue
        if line.startswith(b"#") or b":" not in line:
            continue
        name, value = line.split(b":", 1)
        if value.startswith(b":"):
            value = base64.b64decode(value[1:].strip(), validate=True)
        else:
            value = value.lstrip(b" ")
        current.setdefault(name.decode("ascii").lower(), []).append(value)
    return records


def sid_string(raw):
    if len(raw) < 8 or len(raw) != 8 + 4 * raw[1]:
        raise ValueError("SID inválido")
    authority = int.from_bytes(raw[2:8], "big")
    parts = [int.from_bytes(raw[i:i + 4], "little") for i in range(8, len(raw), 4)]
    return "-".join(str(part) for part in [f"S-{raw[0]}", authority, *parts])


def ldap_query(base, scope, search_filter, attributes, env):
    result = subprocess.run(
        ["/usr/bin/ldapsearch", "-LLL", "-Q", "-N", "-Y", "GSSAPI", "-O", "minssf=128",
         "-H", CONTROLLER, "-b", base, "-s", scope, search_filter, *attributes],
        env=env, check=True, timeout=3, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    return ldap_records(result.stdout)


def user_context(principal, env):
    escaped = "".join(chr(92) + format(byte, "02x") for byte in principal.encode("utf-8"))
    records = ldap_query(
        AD_BASE, "sub",
        "(&(objectCategory=person)(objectClass=user)"
        f"(userPrincipalName={escaped})"
        "(!(userAccountControl:1.2.840.113556.1.4.803:=2)))",
        ["1.1"], env,
    )
    if len(records) != 1 or "dn" not in records[0]:
        return None
    dn = records[0]["dn"][0].decode("utf-8")
    records = ldap_query(dn, "base", "(objectClass=user)", ["objectSid", "tokenGroups"], env)
    if len(records) != 1 or not records[0].get("objectsid"):
        raise ValueError("Identidade AD indisponível")
    record = records[0]
    # tokenGroups contém os grupos de segurança transitivos, inclusive grupos aninhados.
    if not record.get("tokengroups"):
        raise ValueError("Grupos de segurança indisponíveis")
    sids = {sid_string(raw) for raw in record["tokengroups"]}
    sids.update({sid_string(record["objectsid"][0]), "S-1-1-0", "S-1-5-11"})
    return {"dn": dn, "sids": sids}


def parent_dn(dn):
    escaped = False
    for index, char in enumerate(dn):
        if escaped:
            escaped = False
        elif char == chr(92):
            escaped = True
        elif char == ",":
            return dn[index + 1:]
    return ""


def can_apply(policy, sids):
    for right in ("read", "apply"):
        allowed = False
        for rule in policy["permissions"]:
            if rule[right] and rule["sid"] in sids:
                allowed = not rule["deny"]
                break
        if not allowed:
            return False
    return True


def filters_match(filters, sids):
    result = None
    for item in filters:
        matches = item["sid"] in sids
        if item["negate"]:
            matches = not matches
        if result is None:
            result = matches
        elif item["operator"] == "OR":
            result = result or matches
        else:
            result = result and matches
    return result is not False


def applied_policies(context, catalog):
    scopes = {scope["dn"].casefold(): scope for scope in catalog["scopes"]}
    ancestry = []
    dn = parent_dn(context["dn"])
    while dn:
        ancestry.append(dn.casefold())
        dn = parent_dn(dn)
    inherited = []
    enforced = []
    for dn in reversed(ancestry):
        scope = scopes.get(dn)
        if not scope:
            continue
        if scope["block"]:
            inherited.clear()
        current_enforced = []
        for link in reversed(scope["links"]):
            options = link["options"]
            if options & 1:
                continue
            if options & 2:
                current_enforced.append(link["id"])
            else:
                inherited.append(link["id"])
        enforced = current_enforced + enforced
    policies = {policy["id"]: policy for policy in catalog["policies"]}
    return [
        policies[identifier] for identifier in inherited + enforced
        if identifier in policies and can_apply(policies[identifier], context["sids"])
    ]


def resolve_shortcuts(context, catalog):
    by_path = {}
    for policy in applied_policies(context, catalog):
        for shortcut in policy["shortcuts"]:
            if not filters_match(shortcut["filters"], context["sids"]):
                continue
            key = shortcut["path"].casefold()
            action = shortcut["action"]
            if action == "D":
                by_path.pop(key, None)
            elif action in ("C", "U", "R") and re.match(r"^https?://", shortcut["url"] or "", re.I):
                if action != "C" or key not in by_path:
                    by_path[key] = {
                        "title": shortcut["title"],
                        "description": "Atalho do setor",
                        "url": shortcut["url"],
                    }
    return [shortcut for shortcut in by_path.values() if not is_portal_shortcut(shortcut)]



def is_portal_shortcut(shortcut):
    """Omite o próprio portal dos cards sem alterar a GPO do atalho."""
    title = re.sub(r"[^a-z0-9]", "", shortcut.get("title", "").casefold())
    if title in {"sistemasnsp", "portaldesistemasnsp"}:
        return True
    parsed = urlsplit(shortcut["url"])
    return (parsed.netloc.lower() in {"portal.example.test", "portal.example.test:8083", "192.0.2.40:8083"}
            and parsed.path.lower() in {"", "/", "/home.html", "/index.html"})


def merge_shortcuts(*collections):
    # Cards já editados no portal têm preferência sobre nomes dos atalhos da GPO.
    unique = {}
    for collection in collections:
        for shortcut in collection:
            parsed = urlsplit(shortcut["url"])
            key = urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(),
                             parsed.path or "/", parsed.query, parsed.fragment))
            unique.setdefault(key, shortcut)
    return list(unique.values())
