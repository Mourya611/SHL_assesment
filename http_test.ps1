$health = Invoke-RestMethod -Uri 'http://127.0.0.1:8001/health' -Method Get
Write-Output ('HEALTH ' + ($health | ConvertTo-Json -Compress))

$clarifyBody = @{
  messages = @(
    @{
      role = 'user'
      content = 'Need assessments for a developer'
    }
  )
} | ConvertTo-Json -Depth 5

$clarify = Invoke-RestMethod -Uri 'http://127.0.0.1:8001/chat' -Method Post -ContentType 'application/json' -Body $clarifyBody
Write-Output ('CLARIFY ' + ($clarify | ConvertTo-Json -Compress))

$recommendBody = @{
  messages = @(
    @{
      role = 'user'
      content = 'Hiring a Java developer who works with stakeholders'
    },
    @{
      role = 'assistant'
      content = 'Sure. What is seniority level?'
    },
    @{
      role = 'user'
      content = 'Mid-level, around 4 years'
    }
  )
} | ConvertTo-Json -Depth 5

$recommend = Invoke-RestMethod -Uri 'http://127.0.0.1:8001/chat' -Method Post -ContentType 'application/json' -Body $recommendBody
Write-Output ('RECOMMEND ' + ($recommend | ConvertTo-Json -Compress))
