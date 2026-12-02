# NSP · Portal de Sistemas

Portal interno do Hospital Exemplo para reunir sistemas MV, serviços NSP, ramais e atalhos de cada setor.

## Recursos

- Cards organizados por categoria, busca de sistemas e consulta de ramais.
- Autenticação integrada do Windows por Kerberos, com autorização por grupos do Active Directory.
- Atalhos de setor resolvidos a partir de um catálogo exportado das GPOs de usuário, respeitando vínculos, permissões e ações de exclusão suportadas pelo importador.
- Escolha de Chrome ou Cent Browser para Administrativo e Prontuário, usando protocolos registrados no Windows por GPO.
- Interact e Departamento Pessoal direcionados ao Firefox; quando o portal já está no Firefox, os links abrem diretamente em outra aba.
- Temas Claro e Escuro; contas autorizadas da TI podem escolher Claro, Azul ou Preto em um interruptor de três posições.
- Compatibilidade verificada no Chrome 87.0.4280.141, incluindo o alinhamento ao alternar entre páginas curtas e longas.

## Organização

```text
home.html                    página principal e cards públicos
ramais.html                  lista de ramais e contatos
portal.css                   estilos e temas
portal.js                    busca, categorias, atalhos e escolha do navegador
tema.js                      preferências de tema e elegibilidade da TI
ramais.js                    busca e navegação dos ramais
indice-ramais.js              índice gerado a partir de ramais.html
nsp-icons/                   ícones dos cards
deploy/sso/atalhos.py         CGI de atalhos e identidade do usuário
deploy/sso/gpo_shortcuts.py   autorização e resolução dos atalhos de GPO
deploy/exportar-atalhos-gpo.ps1  exportador do AD/SYSVOL
deploy/gerar-pacote.ps1       empacotamento da interface
```

## Revisão local

Abra `home.html` no navegador. As abas MV e NSP e a consulta de ramais podem ser revisadas sem backend.

Para a prévia visual da TI, abra `home.html?piloto=ti` por `file://`. Essa prévia usa `deploy/previa-ti.js`; não autentica usuários e não autoriza acesso no servidor. No ambiente publicado, a identidade e os grupos são verificados pelo backend.

## Implantação interna

A interface é servida pelo Nginx na porta **8083**, com arquivos em `/dados/nsp`. A origem usada pelo login integrado é `http://portal.example.test:8083`.

A autenticação e o CGI usam Apache com `mod_auth_gssapi`, escutando somente em `127.0.0.1:18083`. As configurações ficam em `/etc/nsp-sso`; o serviço é `nsp-sso`. Consulte os exemplos em `deploy/sso/` e o guia de interface em [LEIA-ME.md](LEIA-ME.md). Ajuste os exemplos ao ambiente antes de instalar.

O keytab `/etc/nsp-sso/http.keytab` é provisionado fora do Git. Preserve as permissões do CGI (`0750`, grupo `nsp-sso`) e dos dados privados (`0640`). Scripts Python executáveis precisam de quebras de linha **LF**: CRLF no shebang impede a execução no Linux.

O caminho completo de implantação deve ficar no volume `/dados`; não copie toda a pasta de trabalho para a raiz pública do Nginx. Catálogos de AD e arquivos de autenticação ficam fora do document root.

## Atualizar o catálogo das GPOs

A sincronização atual é **manual**. Criar ou alterar GPOs, vínculos, filtros, URLs ou ações exige gerar e publicar novamente o catálogo. `gpupdate` na estação não atualiza o catálogo do servidor.

Em uma máquina Windows autorizada a ler AD e SYSVOL:

```powershell
.\deploy\exportar-atalhos-gpo.ps1
```

O script gera `deploy/sso/gpo-catalog.json` e um relatório de itens não importados. Esses arquivos são privados e ignorados pelo Git. Eles não são distribuídos no pacote público da interface.

Envie o catálogo ao servidor:

```powershell
scp deploy/sso/gpo-catalog.json ti@192.0.2.40:/tmp/gpo-catalog.json
```

No servidor, faça backup antes de instalar:

```sh
sudo cp -p /etc/nsp-sso/gpo-catalog.json "/etc/nsp-sso/gpo-catalog.json.bak-$(date +%Y%m%d-%H%M%S)"
```

```sh
sudo install -o root -g nsp-sso -m 0640 /tmp/gpo-catalog.json /etc/nsp-sso/gpo-catalog.json
```

A próxima consulta do portal usa o catálogo novo; não é necessário reiniciar o serviço. A associação de usuários a grupos existentes é consultada no AD ao carregar a página, sujeita à replicação entre controladores.

O importador lê atalhos de **Configuração do Usuário**. Atalhos somente em Configuração do Computador e caminhos de pastas compartilhadas não viram cards web. Para evitar atalhos na área de trabalho, eles podem ficar em `%APPDATA%\NSP\Atalhos`, mantendo o vínculo da GPO na OU dos usuários.

## Navegadores e protocolos

Os protocolos `nsp-mv-chrome-*`, `nsp-mv-cent-*`, `nsp-interact` e `nsp-meurh` dependem de registro local e das políticas de autorização do navegador. Confira o caminho real do executável em cada estação. Os exemplos `deploy/nsp-mv-navegadores.reg` são referências e precisam ser ajustados: o Cent da MV também pode estar em `C:\Program Files (x86)\MV INFORMATICA NORDESTE LTDA\CentBrowser\CentBrowser.exe`.

As políticas de Flash, permissões de pop-ups e configurações dos programas legados são administradas nas GPOs do ambiente. O portal apenas direciona o acesso; este repositório não instala navegadores ou plugins automaticamente.

## Testes

```sh
python -m unittest discover -s deploy/sso -p 'test_*.py'
```

```sh
node --check portal.js
node --check tema.js
node --check ramais.js
```

Os testes cobrem permissões e precedência das GPOs, exclusões, remoção do card redundante do próprio portal e seleção da paleta preta pelo grupo TI. Não se conectam ao AD real.

## Versionamento

Este repositório privado contém código, testes, recursos visuais e exemplos de implantação. Keytabs, credenciais, exportações reais do AD, backups, capturas de tela e pacotes gerados ficam fora do Git. Endereços internos presentes nos exemplos devem ser tratados como configuração do ambiente.

Atualizar este repositório **não publica automaticamente no servidor 1.40**. A sincronização automática das GPOs também não está implantada.
