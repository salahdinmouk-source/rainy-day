# Downloads the books into "library", next to the program. Safe to stop and start again: it carries on where it was.
# Started by "Get the books.cmd". The books come from Kiwix, always the newest edition.
param([string]$Choice = "", [string]$Only = "")
$ProgressPreference = "SilentlyContinue"
$top = Split-Path -Parent $PSScriptRoot
$library = Join-Path $top "library"
$site = "https://download.kiwix.org/zim"

# set, folder on the site, name without the date, size in MB (about)
$books = @(
    @(1, "zimit", "nhs.uk_en_medicines", 15), @(1, "other", "usda-2015_en", 20), @(1, "other", "zimgit-water_en", 21), @(1, "other", "zimgit-knots_en", 28),
    @(1, "zimit", "irp.fas.org_en_military-medicine", 65), @(1, "other", "zimgit-medicine_en", 70), @(1, "other", "zimgit-food-preparation_en", 98),
    @(1, "other", "gardenology.org_en_all_full", 114), @(1, "stack_exchange", "outdoors.stackexchange.com_en_all", 142), @(1, "other", "zimgit-post-disaster_en", 645),
    @(2, "stack_exchange", "sustainability.stackexchange.com_en_all", 28), @(2, "stack_exchange", "ham.stackexchange.com_en_all", 77), @(2, "stack_exchange", "cooking.stackexchange.com_en_all", 238),
    @(2, "stack_exchange", "mechanics.stackexchange.com_en_all", 342), @(2, "zimit", "cd3wdproject.org_en_all", 573), @(2, "other", "appropedia_en_all_maxi", 582),
    @(2, "zimit", "solar.lowtechmagazine.com_mul_all", 701), @(2, "other", "energypedia_en_all_nopic", 723), @(2, "stack_exchange", "gardening.stackexchange.com_en_all", 933),
    @(2, "stack_exchange", "diy.stackexchange.com_en_all", 2086), @(2, "other", "mdwiki_en_all_maxi", 2303), @(2, "ifixit", "ifixit_en_all", 4261),
    @(3, "wikipedia", "wikipedia_ary_all_nopic", 67), @(3, "wikipedia", "wikipedia_en_top1m_nopic", 23279)
)

function Get-Edition($folder, $name) {
    $page = (& curl.exe -sSfL --retry 5 --connect-timeout 30 "$site/$folder/") -join "`n"
    $found = [regex]::Matches($page, 'href="(' + [regex]::Escape($name) + '_\d{4}-\d\d[a-z]?\.zim)"') | ForEach-Object { $_.Groups[1].Value } | Sort-Object
    @($found)[-1]
}

function Get-Book($folder, $name) {
    if (@(Get-ChildItem -Filter "$name*.zim" | Where-Object { $_.Name -match ('^' + [regex]::Escape($name) + '_\d{4}-\d\d[a-z]?\.zim$') }).Count) { Write-Host "  already here"; return $true }
    $file = Get-Edition $folder $name
    if (-not $file) { Write-Host "  the site did not answer, or no longer has this book"; return $false }
    $url = "$site/$folder/$file"; $part = "$file.part"
    $want = [regex]::Match(((& curl.exe -sSfL --retry 5 --connect-timeout 30 "$url.sha256") -join " "), '\b[0-9a-f]{64}\b').Value
    $sizes = [regex]::Matches(((& curl.exe -sSfIL --retry 5 --connect-timeout 30 $url) -join "`n"), '(?im)^content-length:\s*(\d+)')
    if (-not $want -or -not $sizes.Count) { Write-Host "  the site did not answer"; return $false }
    $size = [long]$sizes[$sizes.Count - 1].Groups[1].Value
    $stuck = 0; $damaged = 0
    while ($stuck -lt 20 -and $damaged -lt 2) {
        $have = if (Test-Path -LiteralPath $part) { (Get-Item -LiteralPath $part).Length } else { 0 }
        if ($have -lt $size) {
            & curl.exe -fL -# -C - --connect-timeout 30 --speed-limit 1000 --speed-time 60 -o $part $url
            $now = if (Test-Path -LiteralPath $part) { (Get-Item -LiteralPath $part).Length } else { 0 }
            if ($now -gt $have) { $stuck = 0 } else { $stuck++ }
            if ($now -lt $size) { Write-Host "  the connection dropped, carrying on..."; Start-Sleep -Seconds ([Math]::Min(30, 3 + 3 * $stuck)) }
            continue
        }
        Write-Host "  checking that it arrived whole..."
        if ((Get-FileHash -LiteralPath $part -Algorithm SHA256).Hash -eq $want) { Move-Item -LiteralPath $part -Destination $file; Write-Host "  done"; return $true }
        Write-Host "  it arrived damaged, starting this one again"; Remove-Item -LiteralPath $part; $damaged++
    }
    Write-Host "  could not be finished"
    $false
}

if (-not (Get-Command curl.exe -ErrorAction SilentlyContinue)) { Write-Host "This needs Windows 10 (2018 or later) or Windows 11."; exit 1 }
Write-Host "`nBOOKS FOR RAINY DAY`n"
if (-not $Only) {
    Write-Host "  1   The essentials: first aid, water, food, survival, plants         1.2 GB"
    Write-Host "  2   All of that, plus illnesses, repair, building, power and radio    14 GB"
    Write-Host "  3   Everything, with Wikipedia                                        37 GB`n"
    while ($Choice -notmatch '^[123]$') { $Choice = (Read-Host "Type 1, 2 or 3 and press Enter").Trim() }
    $wanted = @($books | Where-Object { $_[0] -le [int]$Choice })
} else { $names = $Only.Split(","); $wanted = @($books | Where-Object { $names -contains $_[2] }) }

New-Item -ItemType Directory -Force -Path $library | Out-Null
Set-Location -LiteralPath $library
$drive = New-Object IO.DriveInfo ([IO.Path]::GetPathRoot($library))
$missing = @($wanted | Where-Object { -not (Test-Path "$($_[2])_*.zim") })
$need = 0; foreach ($b in $missing) { $need += $b[3] }
foreach ($p in Get-ChildItem -Filter "*.part") { $need -= $p.Length / 1MB }
if ($drive.AvailableFreeSpace / 1MB -lt $need + 300) { Write-Host ("Not enough room: this needs about {0:N1} GB more on {1}, which has {2:N1} GB free." -f ($need / 1000), $drive.Name, ($drive.AvailableFreeSpace / 1GB)); exit 1 }
if ($drive.DriveFormat -like "FAT*" -and @($missing | Where-Object { $_[3] -gt 4200 }).Count) {
    Write-Host "This drive is formatted as $($drive.DriveFormat), which cannot hold files over 4 GB (iFixit and Wikipedia are larger)."
    Write-Host "Use a drive formatted as exFAT or NTFS, or choose 1."; exit 1
}

Write-Host "`nYou can close this window at any time. Open it again to carry on.`n"
$failed = @(); $n = 0
foreach ($b in $wanted) {
    $n++; Write-Host ("[{0} of {1}] {2}, about {3:N0} MB" -f $n, $wanted.Count, $b[2], $b[3])
    if (-not (Get-Book $b[1] $b[2])) { $failed += $b[2] }
}

Write-Host "`nMaking the PDF manuals searchable. This can take a few minutes..."
$index = Start-Process -FilePath (Join-Path $top "Rainy Day.exe") -ArgumentList "--index" -PassThru -Wait
if ($index.ExitCode -ne 0) { $failed += "the search index of the manuals" }

if ($failed.Count) { Write-Host "`nNOT FINISHED. Open this again to try once more: $($failed -join ', ')"; exit 1 }
Write-Host "`nALL DONE. Close this window and open Rainy Day."
