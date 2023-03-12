

### TODO:
- Unit tests
- Rest API all routes

### Backlog:
- shrink buckets, rebalance
- subj cache
- pause abtest
- rm feats and vars
- Packaging&Docker
- HelmChart
- pylint, coverage, pyformat

### Cheatsheet
```
docker run -it --name psql \
    -e POSTGRES_DB=flaggery \
    -e POSTGRES_USER=flaggery \
    -e POSTGRES_PASSWORD=12345 \
    -p 5432:5432 postgres

uvicorn --reload \
    --host 0.0.0.0 \
    --port 8080 \
    --log-level debug \
    flaggery.rest:main
```
