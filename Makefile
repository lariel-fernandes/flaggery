
format:
	poetry run black \
	 --line-length 120 \
	 --exclude "flaggery/db/migrations|.venv" .

format-check:
	poetry run black --check \
	 --line-length 120 \
	 --exclude "flaggery/db/migrations|.venv" .

lint-check:
	poetry run pylint .

test-integration:
	docker run -d --rm --name psql \
      -e POSTGRES_DB=flaggery \
      -e POSTGRES_USER=flaggery \
      -e POSTGRES_PASSWORD=12345 \
      -p 5432:5432 postgres
	sleep 1
	- poetry run pytest -v ./tests/integration
	docker rm -f psql

test-unit:
	poetry run pytest -v ./tests/unit
