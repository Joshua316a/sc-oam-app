#!/bin/bash
set -e

CONFIG_FILE="/etc/sc-oam/db-access.conf"
PG_HBA_CONF="/etc/postgresql/pg_hba.conf"

# Read config or use defaults
DB_ACCESS_MODE="${DB_ACCESS_MODE:-lan}"
DB_ALLOWED_IPS="${DB_ALLOWED_IPS:-}"

# Override from config file if it exists
if [ -f "$CONFIG_FILE" ]; then
    . "$CONFIG_FILE"
fi

echo "=== Generating pg_hba.conf ==="
echo "Mode: $DB_ACCESS_MODE"
echo "Allowed IPs: ${DB_ALLOWED_IPS:-none (LAN mode)}"

# Write pg_hba.conf
cat > "$PG_HBA_CONF" << EOF
# PostgreSQL Host-Based Authentication
# Auto-generated at container startup - DO NOT EDIT DIRECTLY
# Mode: ${DB_ACCESS_MODE}

# Local Docker network (Core backend)
host    sc_oam_qa       oam_user        172.18.0.0/16           md5

EOF

if [ "${DB_ACCESS_MODE}" = "advanced" ] && [ -n "${DB_ALLOWED_IPS}" ]; then
    echo "# Advanced mode - specific Game Agent IPs only" >> "$PG_HBA_CONF"
    IFS=',' read -ra IP_ARRAY <<< "${DB_ALLOWED_IPS}"
    for ip in "${IP_ARRAY[@]}"; do
        trimmed_ip=$(echo "$ip" | xargs)
        if [ -n "$trimmed_ip" ]; then
            echo "host    sc_oam_qa       oam_user        ${trimmed_ip}/32           md5" >> "$PG_HBA_CONF"
        fi
    done
else
    echo "# Standard mode - entire LAN subnet" >> "$PG_HBA_CONF"
    echo "host    sc_oam_qa       oam_user        192.168.1.0/24          md5" >> "$PG_HBA_CONF"
fi

echo "# Deny everything else" >> "$PG_HBA_CONF"
echo "host    all             all             0.0.0.0/0               reject" >> "$PG_HBA_CONF"

echo "=== pg_hba.conf ==="
cat "$PG_HBA_CONF"
echo "=== Done ==="