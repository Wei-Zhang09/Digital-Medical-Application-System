<#
把原始 .doc 模板转成 python-docx 可编辑的 .docx，供 export_training_report.py 使用。
用法：powershell -ExecutionPolicy Bypass -File scripts/prepare_training_tpl.ps1
注意：脚本内不硬编码中文文件名，避免 PowerShell 5.1 按 ANSI 读取 UTF-8 脚本时乱码。
#>
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$tplDir = Join-Path $root 'docs\templates'
$src = (Get-ChildItem -LiteralPath $tplDir -Filter '*.doc' | Select-Object -First 1).FullName
if (-not $src) { throw "模板目录下没有 .doc 文件：$tplDir" }
$tmp = Join-Path $env:TEMP 'tpl.docx'
$w = New-Object -ComObject Word.Application
$w.Visible = $false
try {
    $d = $w.Documents.Open($src)
    $d.SaveAs2($tmp, 16)
    $d.Close()
    Write-Output "已生成：$tmp"
} finally {
    $w.Quit()
}
