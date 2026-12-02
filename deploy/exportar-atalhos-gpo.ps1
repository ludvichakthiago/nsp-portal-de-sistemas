param(
    [string]$Controller = 'dc02.example.test',
    [string]$Output = (Join-Path $PSScriptRoot 'sso\gpo-catalog.json')
)
$ErrorActionPreference = 'Stop'
$base = 'DC=example,DC=test'
$root = [ADSI]"LDAP://$Controller/$base"
function Search-Directory([string]$Filter, [string[]]$Attributes) {
    $search = [DirectoryServices.DirectorySearcher]::new($root)
    $search.Filter = $Filter
    $search.PageSize = 500
    foreach ($attribute in $Attributes) { [void]$search.PropertiesToLoad.Add($attribute) }
    try { @($search.FindAll()) } finally { $search.Dispose() }
}
function Attribute($Result, [string]$Name) {
    $values = $Result.Properties[$Name.ToLowerInvariant()]
    if ($values.Count) { [string]$values[0] } else { '' }
}
function Web-Url($Properties) {
    $target = $Properties.GetAttribute('targetPath').Trim()
    $arguments = $Properties.GetAttribute('arguments').Trim()
    if ($target -match '^https?://') { return $target }
    if ($arguments -match '(?i)(?:^|\s|")(?<url>https?://[^"\s]+)') { return $Matches.url }
    if ($target -match '(?i)(chrome|firefox|msedge|opera|iexplore|centbrowser)\.exe$' -and
        $arguments -match '^(?<host>[a-zA-Z0-9][a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?::[0-9]+)?(?:/[^"\s]*)?)/?$') {
        return 'http://' + $Matches.host
    }
    return $null
}
function Read-Filters($Node) {
    $filters = @()
    if (-not $Node.Filters) { return ,$filters }
    foreach ($filter in $Node.Filters.ChildNodes) {
        if ($filter.NodeType -ne 'Element') { continue }
        if ($filter.LocalName -ne 'FilterGroup' -or $filter.GetAttribute('userContext') -ne '1' -or
            $filter.GetAttribute('localGroup') -eq '1' -or -not $filter.GetAttribute('sid')) {
            return $null
        }
        $filters += @{
            sid = $filter.GetAttribute('sid')
            operator = $filter.GetAttribute('bool')
            negate = ($filter.GetAttribute('not') -eq '1')
        }
    }
    return ,$filters
}
$scopes = @(
    foreach ($result in (Search-Directory '(|(objectClass=organizationalUnit)(objectClass=domainDNS))' @('distinguishedName','gPLink','gPOptions'))) {
        $links = @(
            foreach ($match in [regex]::Matches((Attribute $result 'gPLink'), '\[LDAP://CN=(\{[^}]+\}),CN=Policies,CN=System,[^;]+;(\d+)\]', 'IgnoreCase')) {
                @{ id = $match.Groups[1].Value.ToLowerInvariant(); options = [int]$match.Groups[2].Value }
            }
        )
        @{
            dn = Attribute $result 'distinguishedName'
            block = ((Attribute $result 'gPOptions') -eq '1')
            links = $links
        }
    }
)
$policies = @()
$skipped = [Collections.Generic.List[object]]::new()
foreach ($result in (Search-Directory '(objectClass=groupPolicyContainer)' @('displayName','gPCFileSysPath','flags','name','gPCWQLFilter','distinguishedName'))) {
    $name = Attribute $result 'displayName'
    if ($name -match '(?i)^gpo_docs|^docs_|lb.?1000|unitalizadora') { continue }
    if (([int](Attribute $result 'flags') -band 1) -ne 0) { continue }
    $folder = Attribute $result 'gPCFileSysPath'
    $file = Join-Path $folder 'User\Preferences\Shortcuts\Shortcuts.xml'
    if (-not (Test-Path -LiteralPath $file)) { continue }
    [xml]$xml = Get-Content -LiteralPath $file -Raw
    $shortcuts = @()
    foreach ($node in $xml.SelectNodes('//Shortcut')) {
        if ($node.GetAttribute('disabled') -eq '1') { continue }
        $properties = $node.SelectSingleNode('Properties')
        $url = Web-Url $properties
        $action = $properties.GetAttribute('action')
        $shortcutPath = $properties.GetAttribute('shortcutPath')
        if ($action -ne 'D' -and -not $url) { continue }
        $filters = Read-Filters $node
        if ($null -eq $filters -or $node.GetAttribute('removePolicy') -eq '1') {
            $skipped.Add(@{policy=$name;shortcut=$node.GetAttribute('name');reason='Direcionamento ou remoção depende da estação'})
            continue
        }
        $shortcuts += @{
            title = $node.GetAttribute('name')
            url = $url
            action = $action
            path = $shortcutPath
            filters = @($filters)
        }
    }
    if (-not $shortcuts.Count) { continue }
    if (Attribute $result 'gPCWQLFilter') {
        $skipped.Add(@{policy=$name;reason='Filtro WMI depende da estação'})
        continue
    }
    $entry = [ADSI]("LDAP://$Controller/" + (Attribute $result 'distinguishedName'))
    $permissions = @()
    try {
        foreach ($rule in $entry.ObjectSecurity.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
            $rights = [int]$rule.ActiveDirectoryRights
            $allObjects = $rule.ObjectType -eq [guid]::Empty
            $apply = (($rights -band 256) -ne 0) -and
                ($allObjects -or $rule.ObjectType -eq [guid]'edacfd8f-ffb3-11d1-b41d-00a0c968f939')
            $read = (($rights -band 16) -ne 0) -and $allObjects
            if ($apply -or $read) {
                $permissions += @{
                    sid = $rule.IdentityReference.Value
                    deny = ($rule.AccessControlType.ToString() -eq 'Deny')
                    apply = $apply
                    read = $read
                    inherited = $rule.IsInherited
                }
            }
        }
    } finally { $entry.Dispose() }
    $policies += @{
        id = (Attribute $result 'name').ToLowerInvariant()
        name = $name
        permissions = $permissions
        shortcuts = $shortcuts
    }
}
$staticGroups = @{}
foreach ($name in 'Farmacia','ti') {
    $groups = @(Search-Directory "(&(objectClass=group)(sAMAccountName=$name))" @('objectSid'))
    if ($groups.Count -ne 1) { throw "Grupo $name não localizado de forma única." }
    $staticGroups[$name.ToLowerInvariant()] = [Security.Principal.SecurityIdentifier]::new(
        [byte[]]$groups[0].Properties['objectsid'][0],0
    ).Value
}
$catalog = @{
    version = 1
    generated = [DateTime]::UtcNow.ToString('o')
    scopes = $scopes
    policies = $policies
    groups = $staticGroups
}
$json = ConvertTo-Json -InputObject $catalog -Depth 12
[IO.File]::WriteAllText($Output,$json,[Text.UTF8Encoding]::new($false))
$report = [IO.Path]::ChangeExtension($Output,'report.json')
[IO.File]::WriteAllText($report,(ConvertTo-Json -InputObject @($skipped) -Depth 5),[Text.UTF8Encoding]::new($false))
"Catálogo exportado: $($policies.Count) GPOs de usuário, $($scopes.Count) escopos. Pendências: $($skipped.Count)."
