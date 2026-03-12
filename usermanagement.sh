#!/bin/bash
export ELASTIC_URL="http://elastic:elasnetapass@elasticsearch:9200"
export CONSUL_URL="consul"
export KIBANA_URL="http://kibana:5601/kibana"
export mongoUrl="my-mongodb:27017"
export REDIS_URL="redis-server:6379"
cd /opt/ngerecon/smartrecon/ereconflask/usermanagement
. /opt/ngerecon/env3/bin/activate
unbuffer hashframe -p 8100
#2>&1 > /var/log/ngerecon/usermgmt.log
