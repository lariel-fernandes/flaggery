

### TODO:
- bucket rebalance when no abtests and rollouts at 0 or 1
- shrink buckets
- Unit tests
- SqlImpl + alembic for all
- CassImpl
- Rest API all routes
- Diagnostic&Repair tool
- Packaging&Docker
- HelmChart
- migration/adoption script
- backend migration script (e.g.: sql to kv)
- delete/pause for rollouts and abtests (maybe add the paused property to flags)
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
