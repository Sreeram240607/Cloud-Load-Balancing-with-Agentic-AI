# Cloud Load Balancing with Agentic AI

**Dynamic Cloud Load Balancing Framework with Agentic AI-Based
Intelligent Traffic Routing for Containerized Applications**

## About the Project

Traditional load balancing methods such as Round Robin distribute
requests without considering the current condition of backend servers.
This can cause requests to be sent to slow or unavailable servers,
increasing response time and failed requests.

This project develops an Agentic AI-based load balancing framework that
monitors incoming traffic and backend server conditions before selecting
a suitable server. It also checks whether requests meet the defined
Service Level Agreement (SLA) and stores previous routing results to
support future decisions.

The framework uses Python, Flask, Docker, Kubernetes, and Microsoft
Azure.

## Key Features

-   Collects incoming request information such as request rate, type,
    payload size, and endpoint.
-   Classifies workloads as light, medium, or heavy.
-   Identifies normal, high-volume, and burst traffic.
-   Monitors CPU, memory, active connections, latency, and server
    health.
-   Selects backend servers based on their current condition.
-   Checks request latency against a 500 ms SLA.
-   Stores previous routing decisions and SLA results in Agent Memory.
-   Monitors server failures and recovery.
-   Supports backup, data verification, and restoration.
-   Provides a dashboard to monitor requests and server performance.
-   Supports Docker containerization and Kubernetes deployment.

## System Components

  -----------------------------------------------------------------------
  Component                           Description
  ----------------------------------- -----------------------------------
  Traffic Collector                   Collects request rate, request
                                      type, payload size, and endpoint.

  Traffic Profiling Agent             Identifies workload type and
                                      traffic condition.

  Resource Monitoring Agent           Monitors CPU, memory, connections,
                                      latency, and server health.

  Decision/Routing Agent              Selects a suitable backend server
                                      using current metrics and
                                      historical results.

  SLA Reflection Agent                Checks whether requests meet the
                                      500 ms SLA.

  Agent Memory                        Stores previous routing experiences
                                      and SLA results.

  Failure Monitoring                  Tracks backend server failures and
                                      recovery.

  Backup and Disaster Management      Supports backup, verification, and
                                      restoration of stored data.

  Monitoring Dashboard                Displays request statistics,
                                      latency, routing, and SLA
                                      information.
  -----------------------------------------------------------------------

## How the System Works

1.  A user sends a request to the load balancer.
2.  The Traffic Collector collects the request details.
3.  The Traffic Profiling Agent identifies the workload and traffic
    condition.
4.  The Resource Monitoring Agent checks the status and resource usage
    of backend servers.
5.  The Decision/Routing Agent selects a suitable healthy server.
6.  The request is forwarded to the selected backend server.
7.  The system records request latency and checks the result against the
    500 ms SLA.
8.  Agent Memory stores the routing result for future decisions.
9.  Failure monitoring and backup mechanisms help improve system
    reliability.

## Intelligent Routing

The Decision/Routing Agent considers the following information before
selecting a backend server:

-   CPU utilization
-   Memory utilization
-   Number of active connections
-   Server response latency
-   Server health and restart count
-   Workload type
-   Traffic condition
-   Previous SLA performance
-   Number of requests previously assigned to the server

Only healthy servers are considered for routing. The system gives
preference to servers with better suitability and historical SLA
performance. It also considers how many requests each server has already
received to avoid unfair distribution.

## Technology Stack

  Technology                       Usage
  -------------------------------- --------------------------------------------------------------
  Python                           Application and routing logic
  Flask                            Backend services, load balancer, and dashboard
  Requests                         HTTP communication
  Docker                           Containerization
  Kubernetes                       Container orchestration
  MySQL                            Storage for agent memory, as described in the project report
  Microsoft Azure                  Cloud platform
  Azure Kubernetes Service (AKS)   Managed Kubernetes deployment
  Chart.js                         Dashboard charts

## Evaluation and Results

The framework was compared with the traditional Round Robin load
balancing method under three scenarios. The SLA threshold was set to
**500 ms**.

### SLA Compliance and Failed Requests

  -------------------------------------------------------------------------
  Scenario         Round Robin Agentic AI SLA      RR Failed     Agentic AI
                           SLA                      Requests         Failed
                                                                   Requests
  ------------- -------------- -------------- -------------- --------------
  All servers            99.9%          99.3%           0.0%           0.0%
  healthy                                                    

  Server 3               66.7%          99.7%          33.3%           0.0%
  unavailable                                                

  Server 3 slow          66.7%          99.5%           0.0%           0.0%
  (+600 ms)                                                  
  -------------------------------------------------------------------------

### p95 Latency in the Slow Server Scenario

  Method                p95 Latency
  ------------------- -------------
  Round Robin                918 ms
  Agentic AI Router          367 ms

### Results Summary

-   When all servers were healthy, Round Robin achieved slightly higher
    SLA compliance.
-   When Server 3 was unavailable, the Agentic AI router improved SLA
    compliance from 66.7% to 99.7%.
-   In the server failure scenario, failed requests were reduced from
    33.3% to 0%.
-   When Server 3 experienced an additional 600 ms delay, the Agentic AI
    router reduced p95 latency from 918 ms to 367 ms.

These results show that intelligent routing is especially useful when
backend servers are slow or unavailable.

## Project Setup

### Prerequisites

-   Python 3.12
-   Docker Desktop
-   Kubernetes-enabled Docker Desktop or a Kubernetes cluster
-   `kubectl`
-   Azure CLI (for Azure deployment)

### 1. Clone the Repository

``` bash
git clone https://github.com/Sreeram240607/Cloud-Load-Balancing-with-Agentic-AI.git
cd Cloud-Load-Balancing-with-Agentic-AI
```

### 2. Create a Virtual Environment

**Windows Command Prompt:**

``` cmd
python -m venv .venv
.venv\Scripts\activate
```

**Windows PowerShell:**

``` powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

``` bash
pip install Flask requests
```

Install any additional packages required by the project.

## Docker Execution

The project uses three backend servers running in separate Docker
containers.

### 1. Check Docker

``` bash
docker --version
docker info
```

### 2. Build Docker Images

Run these commands from the directory containing the relevant Dockerfile
and application files:

``` bash
docker build -t flask1 .
docker build -t flask2 .
docker build -t flask3 .
```

### 3. Run Backend Containers

``` bash
docker run -d -p 5001:5000 --name server1 flask1
docker run -d -p 5002:5000 --name server2 flask2
docker run -d -p 5003:5000 --name server3 flask3
```

### 4. Verify Containers

``` bash
docker images
docker ps
docker ps -a
```

### 5. View Container Logs

``` bash
docker logs server1
docker logs server2
docker logs server3
```

## Running the Application

Run the required Python processes in separate terminals.

### Start Backend Servers

``` bash
python server1.py
python server2.py
python server3.py
```

If you are running the application through its general Flask entry
point, use:

``` bash
python app.py
```

### Start the Load Balancer

``` bash
python load_balancer.py
```

### Start Simulated Users

``` bash
python fake_user.py
```

The simulated users send requests through the load balancer so that
request distribution and monitoring can be tested.

### Open the Dashboard

``` text
http://localhost:8000
```

## Kubernetes and Azure Deployment

The Kubernetes deployment described in the project report contains three
backend application Pods and one load balancer Pod.

The repository contains Kubernetes configuration files in:

``` text
CloudLoadBalancer/k8s-azure/
```

### Check Kubernetes

``` bash
kubectl get nodes
kubectl get pods
kubectl get services
```

### Apply Kubernetes Configuration

Run this command from the repository root, after confirming that the
manifests are suitable for your cluster:

``` bash
kubectl apply -f CloudLoadBalancer/k8s-azure/
```

### Monitor the Deployment

``` bash
kubectl get pods -o wide
kubectl get services
kubectl get deployments
kubectl get pods -w
```

The project report also describes deployment on Azure Kubernetes Service
(AKS), using a cluster named `cloudlb-aks` in the Central India region.

## Port Configuration

  ------------------------------------------------------------------------
  Component                                     Port Description
  --------------------- ---------------------------- ---------------------
  Backend Server 1                              5001 First backend
                                                     application

  Backend Server 2                              5002 Second backend
                                                     application

  Backend Server 3                              5003 Third backend
                                                     application

  Load Balancer                                 8000 Load balancer and
  Dashboard                                          monitoring dashboard
  ------------------------------------------------------------------------

## Useful Commands

### Docker Commands

  -----------------------------------------------------------------------
  Command                             Purpose
  ----------------------------------- -----------------------------------
  `docker --version`                  Checks the Docker version.

  `docker info`                       Displays Docker Engine information.

  `docker images`                     Lists available images.

  `docker ps`                         Lists running containers.

  `docker ps -a`                      Lists all containers.

  `docker stop server1`               Stops Server 1.

  `docker start server1`              Starts Server 1.

  `docker restart server1`            Restarts Server 1.

  `docker rm server1`                 Removes a stopped container.

  `docker rmi flask1`                 Removes the Flask image.

  `docker logs server1`               Displays Server 1 logs.

  `docker exec -it server1 bash`      Opens a shell inside Server 1.

  `docker pull python:3.12`           Downloads the Python 3.12 image.

  `docker system prune`               Removes unused Docker data. Review
                                      the prompt before confirming.
  -----------------------------------------------------------------------

### Python Commands

  -----------------------------------------------------------------------
  Command                             Purpose
  ----------------------------------- -----------------------------------
  `python app.py`                     Starts the Flask application, if
                                      this is the configured entry point.

  `python server1.py`                 Starts Backend Server 1.

  `python server2.py`                 Starts Backend Server 2.

  `python server3.py`                 Starts Backend Server 3.

  `python load_balancer.py`           Starts the load balancer.

  `python fake_user.py`               Starts the simulated user
                                      generator.
  -----------------------------------------------------------------------

### Windows Commands

  -----------------------------------------------------------------------
  Command                             Purpose
  ----------------------------------- -----------------------------------
  `netstat -ano`                      Displays active ports and process
                                      IDs.

  `taskkill /PID <PID> /F`            Forcefully terminates the process
                                      with the given PID.
  -----------------------------------------------------------------------

## Project Execution Order

  -----------------------------------------------------------------------
                                      Step Activity
  ---------------------------------------- ------------------------------
                                         1 Install Python and required
                                           packages.

                                         2 Install Docker Desktop.

                                         3 Prepare the Flask backend
                                           applications.

                                         4 Create and build Docker
                                           images.

                                         5 Run the three backend
                                           containers.

                                         6 Verify the running containers.

                                         7 Start the load balancer.

                                         8 Open the dashboard at
                                           `http://localhost:8000`.

                                         9 Run the simulated user
                                           generator.

                                        10 Observe request distribution
                                           and server statistics.

                                        11 Deploy the application to
                                           Kubernetes when required.

                                        12 Compare Round Robin and
                                           Agentic AI routing under
                                           different server conditions.
  -----------------------------------------------------------------------

## Future Enhancements

-   Test with larger numbers of users and backend servers.
-   Evaluate more workload and failure scenarios.
-   Improve monitoring and alerting.
-   Automate deployment and configuration.
-   Evaluate performance on larger Kubernetes clusters.

## Research Paper

**Dynamic Cloud Load Balancing Framework with Agentic AI-Based
Intelligent Traffic Routing for Containerized Applications**

The accompanying research paper describes the architecture, agent
components, routing strategy, Docker and Kubernetes deployment, Azure
deployment, and experimental evaluation.

