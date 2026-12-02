# Portal de Sistemas NSP

Abra `home.html` no navegador para revisar o portal. Os atalhos e os destinos ficam no HTML. A aparência fica em `portal.css` e a busca e os filtros em `portal.js`.

## Publicar no servidor 192.0.2.40

O site do Nginx e o pacote usam o nome **nsp**. O portal fica na porta **8083** e em `/dados/nsp`, no mesmo volume do agendamento. Envie os arquivos pelo PowerShell e execute os comandos do servidor na sessão do PuTTY.

Envie o pacote e a configuração pelo PowerShell a partir da pasta do projeto, usando uma conta autorizada no servidor:

```powershell
scp deploy/nsp.tar.gz deploy/nsp.nginx.conf ti@192.0.2.40:/tmp/
```

No PuTTY, confirme que o volume está montado e que a porta está livre:

```bash
findmnt -M /dados
sudo ss -ltn 'sport = :8083'
```

Para a primeira instalação, rode:

```bash
sudo install -d -m 0755 /dados/nsp
sudo tar --no-same-owner -xzf /tmp/nsp.tar.gz -C /dados/nsp
sudo install -m 0644 /tmp/nsp.nginx.conf /etc/nginx/sites-available/nsp
sudo ln -s /etc/nginx/sites-available/nsp /etc/nginx/sites-enabled/nsp
sudo nginx -t && sudo systemctl reload nginx
curl -fsSI http://192.0.2.40:8083/
curl -fsSI http://192.0.2.40:8083/portal.js
```

Se o teste do Nginx falhar na primeira instalação, remova o link recém-criado em `sites-enabled/nsp` antes de tentar novamente. Valide a URL no Chrome 87 em uma estação piloto e nas redes que usarão a GPO. Confira a busca, as categorias, o carregamento do logo e a abertura de um destino MV e de um NSP.

## Atualizar o atalho da GPO

A cópia do atalho nesta pasta abre `\\192.0.2.50\hnsp\TI\homepage\home.html` como argumento do Chrome. Após validar o Nginx, edite o atalho pilotado pela GPO e troque o argumento para `http://192.0.2.40:8083/`. Se a GPO copia um arquivo `.lnk`, faça essa alteração na cópia que a GPO distribui. Se a GPO cria o atalho, ajuste o campo de argumentos no item correspondente.

Execute `gpupdate /force` em uma estação piloto e abra o atalho da área de trabalho. Depois do piloto, aplique a mudança ao restante do hospital. Para voltar ao portal anterior, restaure o argumento original na GPO e atualize a política nos clientes. Mantenha o compartilhamento do 1.50 acessível durante a transição.

## Reempacotar após editar o portal

A partir da pasta do projeto no PowerShell:

```powershell
.\deploy\gerar-pacote.ps1
```

A lista de ramais do portal é uma cópia da lista interna. Ao atualizar o documento de origem, atualize também os registros em `ramais.html` e gere o pacote novamente. O script recria o índice dos ramais e contatos de emergência usado na busca da página inicial. A busca da página de ramais também inclui os telefones da recepção e os canais de rádio.

## Ajustes pendentes do portal

- Sempre iniciar a tela de entrada do portal em modo claro.

Retomar esses ajustes após a configuração do login integrado.
