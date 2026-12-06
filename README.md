# 🏥 Portal de Sistemas

**Sistemas, serviços e atalhos de cada setor em um único lugar.**

![Página inicial do portal com busca de ramais e atalhos para sistemas hospitalares](docs/preview.png)

*Prévia ilustrativa do visual atualizado, gerada com IA e dados de demonstração.*

![HTML](https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white) ![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black) ![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)

Portal corporativo que centraliza o acesso aos sistemas usados no dia a dia. Reúne cards por categoria, pesquisa, consulta de ramais e atalhos personalizados conforme a identidade do usuário no Active Directory.

> **Exemplo público:** contatos, endereços e configurações são fictícios. A identidade visual é neutra e o histórico é independente do ambiente original. Não há serviços reais de demonstração nos endereços apresentados.

## ✨ Funcionalidades

- Sistemas e serviços organizados em abas e categorias.
- Pesquisa de sistemas e consulta de ramais.
- Login integrado do Windows por Kerberos.
- Atalhos de setor conforme vínculos e permissões de GPO suportados pelo importador.
- Escolha de Chrome ou Cent para sistemas que dependem de um navegador específico.
- Abertura de aplicações externas por protocolos registrados no Windows.
- Temas Claro e Azul, com opção Preto para o grupo autorizado da TI.
- Interface responsiva, animações e preferência de aparência por navegador.

## 🧩 Como funciona

```mermaid
flowchart LR
    U[Navegador] --> N[Nginx · interface estática]
    N --> A[Apache · Kerberos]
    A --> P[Python CGI · identidade e atalhos]
    P --> AD[Active Directory · LDAP]
    P --> C[Catálogo JSON de GPOs]
```

A interface geral pode ser visualizada sem autenticação. Na implantação integrada, o backend identifica o usuário, consulta o diretório e resolve seus atalhos a partir do catálogo exportado de AD/SYSVOL.

**A sincronização do catálogo é manual.** Alterações nas GPOs exigem nova exportação e instalação do JSON no servidor. Executar `gpupdate` na estação não atualiza o catálogo do portal.

## 🛠️ Tecnologias e armazenamento

| Camada | Tecnologia | Função |
| --- | --- | --- |
| Interface | HTML, CSS e JavaScript sem framework | Cards, busca, temas e navegação |
| Servidor web | Nginx | Arquivos estáticos e proxy |
| Autenticação | Apache + `mod_auth_gssapi` | Login integrado com Kerberos |
| Backend | Python CGI | Identidade, autorização e atalhos |
| Diretório | Active Directory / LDAP | Usuários, grupos e permissões |
| Exportação | PowerShell | Leitura de GPOs e geração do catálogo |
| Dados | JSON e arquivos estáticos | Atalhos e contatos |

**Não há banco SQL próprio.** O Active Directory fornece a identidade, os atalhos são resolvidos com um catálogo JSON e as preferências visuais ficam no navegador.

## 🚀 Visualizar localmente

Clone o projeto e abra `home.html` no navegador. As abas gerais e os ramais podem ser revisados sem instalar o backend.

Para visualizar os cards demonstrativos da TI, abra `home.html?piloto=ti` usando `file://`. Essa prévia é apenas visual: não autentica usuários nem concede acesso no servidor.

O login integrado depende do backend e do AD. Abrir outro navegador depende também dos protocolos e das políticas configurados na estação. Os arquivos `.reg` são referências para adaptação ao seu ambiente.

## 📁 Organização

```text
home.html                       Página principal e cards
ramais.html                     Contatos demonstrativos
portal.js / portal.css          Interface e interações
tema.js / ramais.js              Aparência e consulta de ramais
nsp-icons/                      Ícones dos cards
deploy/sso/                     Autenticação e backend
deploy/exportar-atalhos-gpo.ps1  Exportação do catálogo
```

## ✅ Testes

Testes do backend, sem conexão com um AD real:

```sh
python -m unittest discover -s deploy/sso -p 'test_*.py'
```

Verificação de sintaxe da interface:

```sh
node --check portal.js
node --check tema.js
node --check ramais.js
```

## 📚 Documentação

- [Arquitetura, implantação e catálogo de GPOs](PROJECT_GUIDE.md)
- [Guia da interface](LEIA-ME.md)
- [Limites do exemplo público](PUBLICATION.md)
- [Preparação e substituição de dados](SANITIZATION.md)

Os domínios `example.test` e endereços TEST-NET são ilustrativos. Configure destinos, grupos e autenticação para seu ambiente. Keytabs, credenciais e catálogos reais devem permanecer fora do Git e da raiz pública do servidor.

**Publicar código no GitHub não implanta o portal nem modifica GPOs.**

