USE cloud_load_balancer;

CREATE TABLE IF NOT EXISTS agent_experiences (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    workload_type VARCHAR(100) NOT NULL,
    traffic_state VARCHAR(100) NOT NULL,
    selected_server VARCHAR(100) NOT NULL,
    actual_latency_ms DOUBLE NOT NULL,
    sla_limit_ms DOUBLE NOT NULL,
    sla_status VARCHAR(30) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_server (selected_server),
    INDEX idx_condition (workload_type, traffic_state)
);

SHOW TABLES;

SELECT * FROM agent_experiences;

SELECT COUNT(*) FROM agent_experiences;
