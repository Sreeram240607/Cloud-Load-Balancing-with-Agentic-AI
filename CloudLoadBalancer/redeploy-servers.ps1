# Rebuild the three backend server images and redeploy them to the
# Docker Desktop cluster. Image names are read from your deployments,
# so nothing needs to be typed.
#
# Run from the folder that contains the "servers" folder:
#     .\redeploy-servers.ps1
# or point it at another folder:
#     .\redeploy-servers.ps1 -Root "D:\path\to\servers"

param([string]$Root = ".\servers")

$node = "desktop-control-plane"

foreach ($i in 1..3) {

    $dir = Join-Path $Root "server$i"

    if (-not (Test-Path (Join-Path $dir "app.py"))) {
        Write-Host "ERROR: $dir\app.py not found. Check the -Root folder."
        exit 1
    }

    $image = kubectl get deployment "server$i" -o jsonpath="{.spec.template.spec.containers[0].image}"
    Write-Host ""
    Write-Host "=== Server ${i}: image '$image' ==="

    Write-Host "Building..."
    docker build -t $image $dir
    if ($LASTEXITCODE -ne 0) { Write-Host "ERROR: build failed for server$i"; exit 1 }

    $tar = "server$i-image.tar"
    docker save -o $tar $image

    Write-Host "Copying into the cluster node..."
    docker cp $tar "${node}:/srv$i.tar"

    if ($image -match "/") { $fullName = "docker.io/$image" } else { $fullName = "docker.io/library/$image" }
    docker exec $node ctr -n k8s.io images rm $fullName
    docker exec $node ctr -n k8s.io images import "/srv$i.tar"

    Remove-Item $tar -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "Restarting the servers..."
foreach ($i in 1..3) { kubectl rollout restart "deployment/server$i" }
foreach ($i in 1..3) { kubectl rollout status "deployment/server$i" --timeout=180s }

Write-Host ""
Write-Host "Done. Check:  kubectl get pods"