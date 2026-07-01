$process = Start-Process python `
  -ArgumentList '-m','uvicorn','main:app','--host','127.0.0.1','--port','8001' `
  -WorkingDirectory 'C:\Users\Nani\OneDrive\Desktop\SHL_Assesment' `
  -WindowStyle Hidden `
  -PassThru

$process.Id | Set-Content -LiteralPath 'C:\Users\Nani\OneDrive\Desktop\SHL_Assesment\uvicorn.pid'
Write-Output $process.Id
