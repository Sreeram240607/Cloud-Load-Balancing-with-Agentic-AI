# Rebuild the load balancer image and redeploy it to the Docker Desktop cluster.
# Run from the CloudLoadBalancer folder:   .\redeploy.ps1

$ErrorActionPreference = "Stop"

$image = "cloud-load-balancer:dev"
$node  = "desktop-control-plane"
$tar   = "cloud-load-balancer-dev.tar"

Write-Host "1/6 Building image..."
docker build -t $image .
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "ERROR: the build FAILED. Nothing was deployed. Run .\redeploy.ps1 again."
    exit 1
}

Write-Host "2/6 Saving image to $tar..."
docker save -o $tar $image

Write-Host "3/6 Copying image into the cluster node..."
docker cp $tar "${node}:/lb.tar"

Write-Host "4/6 Replacing the old image inside the node..."
docker exec $node ctr -n k8s.io images rm "docker.io/library/$image" 2>$null
docker exec $node ctr -n k8s.io images import /lb.tar

Write-Host "5/6 Restarting the load balancer deployment..."
kubectl rollout restart deployment/load-balancer
kubectl rollout status deployment/load-balancer

Write-Host "6/6 Checking the new pod..."
Start-Sleep -Seconds 5
$pod = kubectl get pods -l app=load-balancer --sort-by=.metadata.creationTimestamp -o jsonpath="{.items[-1:].metadata.name}"
kubectl logs $pod | Select-String "Serving|Running on|Error|Traceback"

Write-Host ""
Write-Host "Done. Start the port-forward again:"
Write-Host "  kubectl port-forward service/load-balancer-service 8000:8000"