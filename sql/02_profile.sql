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
-- normalize_names drops '/', so 'Flow Bytes/s' -> flow_bytess.
SELECT
    count(*) FILTER (WHERE isinf(flow_bytess) OR isnan(flow_bytess) OR flow_bytess IS NULL)          AS bad_flow_bytess,
    count(*) FILTER (WHERE isinf(flow_packetss) OR isnan(flow_packetss) OR flow_packetss IS NULL)    AS bad_flow_packetss
FROM flows;

-- name: top_ports_by_attack
SELECT attack_type, destination_port, count(*) AS n
FROM flows
WHERE is_attack = 1
GROUP BY attack_type, destination_port
QUALIFY row_number() OVER (PARTITION BY attack_type ORDER BY n DESC) <= 3
ORDER BY attack_type, n DESC;
