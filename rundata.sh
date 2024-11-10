#/bin/bash
docker run -d --rm --name elasticsearch \
	-p 9200:9200 -p 9300:9300 -e "discovery.type=single-node" \
	-v esdata7:/usr/share/elasticsearch/data \
	elasticsearch:7.17.25