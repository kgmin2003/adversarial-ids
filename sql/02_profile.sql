-- name: total_rows
SELECT count(*) AS n_rows FROM flows;

-- name: class_balance
SELECT
    attack_type,
    count(*)                                         AS n,
    round(100.0 * count(*) / sum(count(*)) OVER (), 3) AS pct
FROM flows
GROUP BY attack_type
ORDER BY n DESC;

-- name: binary_balance
SELECT is_attack, count(*) AS n FROM flows GROUP BY is_attack ORDER BY is_attack;

-- name: bad_values
-- CIC-IDS2017 is known to contain Infinity / NaN in rate features.
SELECT
    count(*) FILTER (WHERE isinf(flow_bytes_s) OR isnan(flow_bytes_s) OR flow_bytes_s IS NULL)       AS bad_flow_bytes_s,
    count(*) FILTER (WHERE isinf(flow_packets_s) OR isnan(flow_packets_s) OR flow_packets_s IS NULL) AS bad_flow_packets_s
FROM flows;

-- name: top_ports_by_attack
SELECT attack_type, destination_port, count(*) AS n
FROM flows
WHERE is_attack = 1
GROUP BY ALL
QUALIFY row_number() OVER (PARTITION BY attack_type ORDER BY n DESC) <= 3
ORDER BY attack_type, n DESC;
