# Start a local Redis container for development
# Usage: powershell -File scripts\start-redis.ps1

docker run -d --name tp-redis -p 6379:6379 redis:7
Write-Host "Started Redis container 'tp-redis' on localhost:6379"
docker ps --filter name=tp-redis --format "{{.Names}}\t{{.Status}}"
