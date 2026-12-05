#!/bin/bash
echo "timestamp,container,cpu_percent,mem_usage,mem_percent" > "$1"
while true; do
    docker stats --no-stream --format "{{.Name}},{{.CPUPerc}},{{.MemUsage}},{{.MemPerc}}" \
        | sed "s/^/$(date -u +%Y-%m-%dT%H:%M:%SZ),/" >> "$1"
done
