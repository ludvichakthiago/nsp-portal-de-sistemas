#!/usr/bin/python3
import json
import os
import subprocess
import sys
import tempfile
from urllib.parse import parse_qs

KEYTAB = "/etc/nsp-sso/http.keytab"
SERVICE = "HTTP/portal.example.test@EXAMPLE.TEST"
CONTROLLER = "ldap://dc01.example.test"
AD_BASE = "DC=example,DC=test"
FARMACIA_GROUP = "CN=Farmacia,OU=Usuarios-Farmacia," + AD_BASE
TI_GROUP = "CN=ti,OU=Usuarios-Informatica," + AD_BASE
SECTORS = {
    "farmacia": (
        FARMACIA_GROUP, [{
            "title": "Etiqueta por Medicamento",
            "description": "Relatório de etiquetas da Farmácia no MV",
            "url": "http://clinical.example.test/report-executor/report-viewer?id=420",
        }],
    ),
    "ti": (
        TI_GROUP, [
    {
        "title": "CADSUS",
        "description": "Cadastro de usuários do SUS.",
        "url": "https://service-6c8718.example.test/login/",
        "section": "Central da TI",
        "category": "Sistemas Hospitalares",
        "categoryColor": "#48bdff",
        "icon": "nsp-icons/ti-cadsus.png"
    },
    {
        "title": "Editor",
        "description": "Acesso ao editor do ambiente MV.",
        "url": "http://clinical.example.test/mveditor",
        "section": "Central da TI",
        "category": "Sistemas Hospitalares",
        "categoryColor": "#48bdff",
        "icon": "nsp-icons/ti-editor.png"
    },
    {
        "title": "Gestor Fluxo",
        "description": "Gestão de fluxos no ambiente MV.",
        "url": "http://clinical.example.test/mvgestorfluxo",
        "section": "Central da TI",
        "category": "Sistemas Hospitalares",
        "categoryColor": "#48bdff",
        "icon": "nsp-icons/ti-gestorfluxo.png"
    },
    {
        "title": "IDCE",
        "description": "Acesso ao ambiente IDCE.",
        "url": "http://198.51.100.115/idce",
        "section": "Central da TI",
        "category": "Sistemas Hospitalares",
        "categoryColor": "#48bdff",
        "icon": "nsp-icons/ti-idce.png"
    },
    {
        "title": "MPACS",
        "description": "Acesso ao sistema de imagens médicas.",
        "url": "http://198.51.100.115:9001/pacs/public/login",
        "section": "Central da TI",
        "category": "Sistemas Hospitalares",
        "categoryColor": "#48bdff",
        "icon": "nsp-icons/ti-mpacs.png"
    },
    {
        "title": "MV Vivace",
        "description": "Acesso ao sistema MV Vivace.",
        "url": "http://198.51.100.117:5555/entrySignIn",
        "section": "Central da TI",
        "category": "Sistemas Hospitalares",
        "categoryColor": "#48bdff",
        "icon": "nsp-icons/ti-vivace.svg"
    },
    {
        "title": "Painel de Indicador",
        "description": "Visualização de indicadores no MV.",
        "url": "http://clinical.example.test/Painel_PRD",
        "section": "Central da TI",
        "category": "Sistemas Hospitalares",
        "categoryColor": "#48bdff",
        "icon": "nsp-icons/ti-painel.png"
    },
    {
        "title": "Report",
        "description": "Designer de relatórios do MV.",
        "url": "http://clinical.example.test/report-designer",
        "section": "Central da TI",
        "category": "Sistemas Hospitalares",
        "categoryColor": "#48bdff",
        "icon": "nsp-icons/ti-report.png"
    },
    {
        "title": "SACR",
        "description": "Acesso ao sistema SACR do MV.",
        "url": "http://clinical.example.test/sacr",
        "section": "Central da TI",
        "category": "Sistemas Hospitalares",
        "categoryColor": "#48bdff",
        "icon": "nsp-icons/ti-sacr.png"
    },
    {
        "title": "Totem Senha",
        "description": "Acesso ao totem de senhas do MV.",
        "url": "http://clinical.example.test/mvtotemsenha",
        "section": "Central da TI",
        "category": "Sistemas Hospitalares",
        "categoryColor": "#48bdff",
        "icon": "nsp-icons/ti-totemsenha.png"
    },
    {
        "title": "Central de Monitoramento",
        "description": "Acompanhamento dos servidores e serviços do hospital",
        "url": "http://monitor.example.test:8081/",
        "section": "Central da TI",
        "category": "Infraestrutura",
        "categoryColor": "#1bded0",
        "icon": "nsp-icons/ti-idce.png"
    },
    {
        "title": "Firewall 01",
        "description": "Console de administração de rede.",
        "url": "http://192.0.2.1/",
        "section": "Central da TI",
        "category": "Infraestrutura",
        "categoryColor": "#1bded0",
        "icon": "nsp-icons/ti-firewall-01.png"
    },
    {
        "title": "Firewall 02",
        "description": "Console de administração de rede.",
        "url": "http://192.0.2.2/",
        "section": "Central da TI",
        "category": "Infraestrutura",
        "categoryColor": "#1bded0",
        "icon": "nsp-icons/ti-firewall-02.png"
    },
    {
        "title": "InControl",
        "description": "Administração do ambiente InControl.",
        "url": "https://192.0.2.99:4445/#/login",
        "section": "Central da TI",
        "category": "Infraestrutura",
        "categoryColor": "#1bded0",
        "icon": "nsp-icons/ti-incontrol.png"
    },
    {
        "title": "Proxmox",
        "description": "Gerenciamento do ambiente virtual.",
        "url": "https://198.51.100.131:8006/",
        "section": "Central da TI",
        "category": "Infraestrutura",
        "categoryColor": "#1bded0",
        "icon": "nsp-icons/ti-proxmox.png"
    },
    {
        "title": "UniFi",
        "description": "Gerenciamento do ambiente de rede.",
        "url": "https://198.51.100.140:8443/",
        "section": "Central da TI",
        "category": "Infraestrutura",
        "categoryColor": "#1bded0",
        "icon": "nsp-icons/ti-unifi.png"
    },
    {
        "title": "Cervello",
        "description": "Portal de atendimento e suporte.",
        "url": "https://service-716b01.example.test/Portal/",
        "section": "Central da TI",
        "category": "Suporte",
        "categoryColor": "#8274d8",
        "icon": "nsp-icons/ti-cervello.png"
    },
    {
        "title": "Mesh",
        "description": "Portal de acesso e suporte remoto.",
        "url": "https://remote.example.test/",
        "section": "Central da TI",
        "category": "Suporte",
        "categoryColor": "#8274d8",
        "icon": "nsp-icons/ti-mesh.png"
    },
    {
        "title": "Painel Locaweb",
        "description": "Administração do e-mail institucional.",
        "url": "https://mail-admin.example.test/login?service=https%3A%2F%2Fmail-admin.example.test%2Fdomains%2Fexample.org",
        "section": "Central da TI",
        "category": "Comunicação",
        "categoryColor": "#e5a444",
        "icon": "nsp-icons/ti-locaweb-painel.svg"
    },
    {
        "title": "Telefonia",
        "description": "Portal de gestão da telefonia.",
        "url": "https://telephony.example.test/",
        "section": "Central da TI",
        "category": "Comunicação",
        "categoryColor": "#e5a444",
        "icon": "nsp-icons/ti-telefonia.png"
    },
    {
        "title": "Vivo",
        "description": "Acesso ao portal empresarial Vivo.",
        "url": "https://service-564f82.example.test/oauth?logout=true",
        "section": "Central da TI",
        "category": "Comunicação",
        "categoryColor": "#e5a444",
        "icon": "nsp-icons/ti-vivo.png"
    },
    {
        "title": "Central Locaweb",
        "description": "Central do cliente e serviços Locaweb.",
        "url": "https://provider.example.test/",
        "section": "Central da TI",
        "category": "Gestão e Nuvem",
        "categoryColor": "#345bf4",
        "icon": "nsp-icons/ti-locaweb-central.svg"
    },
    {
        "title": "Cloud RM",
        "description": "Acesso ao ambiente Cloud RM da TOTVS.",
        "url": "https://erp.example.test/cloudpass/?forward=%2Flaunchpad%2FlaunchApp%2FEXAMPLE_APPLICATION%2FEXAMPLE_TENANT",
        "section": "Central da TI",
        "category": "Gestão e Nuvem",
        "categoryColor": "#345bf4",
        "icon": "nsp-icons/ti-totvs.png"
    },
    {
        "title": "Google Cloud",
        "description": "Acesso ao Google Workspace.",
        "url": "https://workspace.example.test/",
        "section": "Central da TI",
        "category": "Gestão e Nuvem",
        "categoryColor": "#345bf4",
        "icon": "nsp-icons/ti-google-cloud.png"
    }
],
    ),
}


def escape_filter(value):
    return "".join(f"\\{byte:02x}" for byte in value.encode("utf-8"))


def is_eligible(principal, group, env):
    user_filter = (
        "(&(objectCategory=person)(objectClass=user)"
        f"(userPrincipalName={escape_filter(principal)})"
        "(!(userAccountControl:1.2.840.113556.1.4.803:=2))"
        f"(memberOf:1.2.840.113556.1.4.1941:={escape_filter(group)}))"
    )
    result = subprocess.run(
        ["/usr/bin/ldapsearch", "-LLL", "-Q", "-N", "-Y", "GSSAPI", "-O", "minssf=128",
         "-H", CONTROLLER, "-b", AD_BASE, "-s", "sub", user_filter, "1.1"],
        env=env, check=True, timeout=3, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    return sum(line.startswith((b"dn: ", b"dn:: ")) for line in result.stdout.splitlines()) == 1


def shortcuts_for(principal, requested, appearance=None):
    if appearance is not None:
        appearance["blackTheme"] = False
    username, separator, realm = principal.rpartition("@")
    if not separator or not username or realm.upper() != "EXAMPLE.TEST":
        return []

    sectors = SECTORS.values() if requested == "auto" else (SECTORS[requested],)
    shortcuts = []
    with tempfile.TemporaryDirectory(prefix="nsp-ldap-") as cache:
        env = dict(os.environ, KRB5CCNAME=f"FILE:{cache}/ccache")
        subprocess.run(
            ["/usr/bin/kinit", "-k", "-t", KEYTAB, SERVICE],
            env=env, check=True, timeout=4, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        catalog_path = os.path.join(os.path.dirname(__file__), "gpo-catalog.json")
        if requested == "auto" and os.path.isfile(catalog_path):
            from gpo_shortcuts import load_catalog, merge_shortcuts, resolve_shortcuts, user_context

            catalog = load_catalog()
            context = user_context(principal, env)
            if context is None:
                return []
            if appearance is not None:
                ti_sid = catalog["groups"].get("ti")
                appearance["blackTheme"] = bool(ti_sid and ti_sid in context["sids"])
            for name, (_, candidates) in SECTORS.items():
                if catalog["groups"].get(name) in context["sids"]:
                    shortcuts.extend(candidates)
            return merge_shortcuts(shortcuts, resolve_shortcuts(context, catalog))

        for group, candidates in sectors:
            if is_eligible(principal, group, env):
                if appearance is not None and group == TI_GROUP:
                    appearance["blackTheme"] = True
                shortcuts.extend(candidates)
    return shortcuts


def main():
    status = "200 OK"
    shortcuts = []
    appearance = {"blackTheme": False}
    if os.environ.get("REQUEST_METHOD") != "GET":
        status = "405 Method Not Allowed"
    else:
        try:
            requested = parse_qs(os.environ.get("QUERY_STRING", "")).get("setor", ["farmacia"])
            if len(requested) == 1 and (requested[0] == "auto" or requested[0] in SECTORS):
                shortcuts = shortcuts_for(os.environ.get("REMOTE_USER", ""), requested[0], appearance)
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
            print(f"NSP: consulta Kerberos/LDAP indisponivel ({type(error).__name__})", file=sys.stderr)
            status = "503 Service Unavailable"
    print(f"Status: {status}")
    print("Content-Type: application/json; charset=utf-8")
    print("Cache-Control: no-store")
    print()
    if status != "200 OK":
        appearance["blackTheme"] = False
    print(json.dumps({"shortcuts": shortcuts, "appearance": appearance}))


if __name__ == "__main__":
    main()
