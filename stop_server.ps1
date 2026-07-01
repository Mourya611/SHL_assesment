$pidPath = 'C:\Users\Nani\OneDrive\Desktop\SHL_Assesment\uvicorn.pid'
if (Test-Path $pidPath) {
  $serverPid = Get-Content -LiteralPath $pidPath
  if ($serverPid) {
    Stop-Process -Id $serverPid -ErrorAction SilentlyContinue
  }
  Remove-Item -LiteralPath $pidPath -Force
}
