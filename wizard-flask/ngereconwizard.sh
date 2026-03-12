#!/bin/bash
export ELASTIC_URL="http://elastic:KheRtzuKlaNehczyl8K8@localhost:9200"
export CONSUL_URL="127.0.0.1"
export KIBANA_URL="http://localhost:5601/kibana"
export HASH_MODE="dev"

cd /data/ngerecon/wizard/wizard-flask
source /data/ngerecon/wizard_env/bin/activate

unbuffer hashframe -p 8000 > /var/log/ngerecon/ereconwizard.log 2>&1
