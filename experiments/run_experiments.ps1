param(
    [Parameter(Mandatory = $true)][string]$VmIp,
    [string]$RunTime = "2m"
)

$Remote = "azureuser@$VmIp"
$Repo = "~/lab-equipment-loan-tracker"
$Results = Join-Path $PSScriptRoot "results"
New-Item -ItemType Directory -Force $Results | Out-Null

ssh $Remote "cd $Repo && docker compose exec -T db sh -c 'pg_dump -U `$POSTGRES_USER `$POSTGRES_DB' > ~/backup_`$(date +%Y%m%d_%H%M%S).sql"

foreach ($Web in 1, 3) {
    ssh $Remote "cd $Repo && docker compose up -d --scale web=$Web && docker compose restart nginx"
    foreach ($Users in 10, 50, 100) {
        $Name = "${Users}users_web$Web"
        Write-Host "=== $Name ==="
        ssh $Remote "cd $Repo && docker compose exec -T db sh -c 'psql -q -U `$POSTGRES_USER -d `$POSTGRES_DB' < experiments/reset_test_loans.sql"
        Start-Sleep -Seconds 30
        ssh $Remote "nohup bash $Repo/scripts/collect_stats.sh ~/dockerstats_$Name.csv > /dev/null 2>&1 < /dev/null & echo `$! > ~/collect_stats.pid"
        locust -f (Join-Path $PSScriptRoot "locustfile.py") --headless --users $Users --spawn-rate 10 --run-time $RunTime --host "http://$VmIp" --csv (Join-Path $Results "locust_$Name") --only-summary
        ssh $Remote 'kill $(cat ~/collect_stats.pid)'
        scp "${Remote}:dockerstats_$Name.csv" (Join-Path $Results "dockerstats_$Name.csv")
    }
}
