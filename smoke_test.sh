#!/bin/bash
# Smoke test: verifica que el contenedor arranca y responde en el puerto 9000
IMAGE="sarcaceamsa/platgdia-ceamsa-tag-configurator:latest"
CONTAINER="ceamsa-tag-configurator-smoke"

docker run -d --name $CONTAINER -p 9001:9000 $IMAGE

sleep 5

STATUS=$(docker inspect -f '{{.State.Status}}' $CONTAINER)
echo "Estado del contenedor: $STATUS"

# Verificar que responde en /health o en /
HTTP=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:9001/)
echo "HTTP response: $HTTP"

docker stop $CONTAINER && docker rm $CONTAINER

[ "$STATUS" = "running" ] && [ "$HTTP" = "200" ] && echo "SMOKE TEST: OK" && exit 0
echo "SMOKE TEST: FALLIDO" && exit 1
