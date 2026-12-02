$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '..')
try {
    $html = Get-Content -Raw -Encoding utf8 -LiteralPath 'ramais.html'
    $entries = [System.Collections.Generic.List[object]]::new()
    foreach ($urgent in [regex]::Matches($html, '<dt>([^<]+)</dt><dd>(\d+)</dd>')) {
        $entries.Add(@([Net.WebUtility]::HtmlDecode($urgent.Groups[1].Value), 'Emergência', $urgent.Groups[2].Value))
    }
    $sections = [regex]::Matches($html, '(?s)<section class="extension-group"[^>]*>\s*<h3[^>]*>([^<]+)</h3>(.*?)</section>')
    foreach ($section in $sections) {
        $group = [Net.WebUtility]::HtmlDecode($section.Groups[1].Value)
        foreach ($row in [regex]::Matches($section.Groups[2].Value, '<th scope="row">([^<]+)</th><td class="extension">(\d+)</td>')) {
            $entries.Add(@([Net.WebUtility]::HtmlDecode($row.Groups[1].Value), $group, $row.Groups[2].Value))
        }
    }
    $expected = [regex]::Matches($html, 'class="extension"').Count + [regex]::Matches($html, '<dd>').Count
    if ($entries.Count -eq 0 -or $entries.Count -ne $expected) {
        throw "Índice de ramais incompleto ($($entries.Count) de $expected). Confira a estrutura de ramais.html."
    }
    $json = ConvertTo-Json -InputObject $entries.ToArray() -Depth 3 -Compress
    Set-Content -LiteralPath 'indice-ramais.js' -Encoding utf8 -Value ('window.portalExtensions = ' + $json + ';')
    tar.exe -czf deploy/nsp.tar.gz home.html ramais.html portal.css portal.js ramais.js tema.js indice-ramais.js brand-symbol.svg brand-dark.svg brand.svg simbolo-mv.png simbolo-power-bi.png simbolo-sacr.png simbolo-portaria-chapeu.png simbolo-totem.png nsp-icons
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao gerar pacote.' }
    Write-Output "Pacote atualizado com $($entries.Count) contatos no índice."
} finally {
    Pop-Location
}
