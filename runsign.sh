#!/bin/bash
cd /workspace/ethpq/pqsig/gasprobe
python3 -c "import json;[print(json.dumps(s)) for s in json.load(open('specs.json'))]" | while read -r s; do
 n=$(echo "$s" | jq -r .name); t0=$(date +%s)
 python3 signer.py "$s" > sig_$n.json.new && mv sig_$n.json.new sig_$n.json; echo "$n $(( $(date +%s)-t0 ))s"
done; echo DONE
