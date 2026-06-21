# Earthquake REST API to PostgreSQL Pipeline

![REST API pipeline overview](images/Rest-API.png)

## Overview

This project retrieves earthquake data from the [USGS Earthquake API](https://earthquake.usgs.gov/fdsnws/event/1/) and stores the results in both daily CSV file snapshots and a PostgreSQL database.

The goal was to practice working with REST APIs and extend a basic API extraction script into a small data engineering pipeline.

The pipeline:

* Calls a public REST API with Python
* Retrieves earthquake events from the last 15 days
* Parses the JSON/GeoJSON response
* Transforms the data into a Pandas DataFrame
* Writes daily CSV snapshots
* Upserts the data into PostgreSQL using `event_id` as primary key

## Architecture

```text
USGS Earthquake API
        ↓
Python requests
        ↓
JSON / GeoJSON
        ↓
Pandas DataFrame
        ↓
CSV snapshot + PostgreSQL upsert
```

## Tech Stack

* Python (with libraries Requests, Pandas, SQLAlchemy, psyopg2, python-dotenv)
* PostgreSQL
* pgAdmin4
* Docker

## Setup

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Start PostgreSQL and pgAdmin4 with Docker Compose:

```bash
docker compose up -d
```

Create a `.env` file based on `.env.example`:

```env
POSTGRES_DB=earthquake_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5433

PGADMIN_DEFAULT_EMAIL=your_email@example.com
PGADMIN_DEFAULT_PASSWORD=your_pgadmin_password
```

When git pushes the code, the `.env` file should be ignored as it contains secrets.

## Database Schema

The PostgreSQL database is called:

```text
earthquake_db
```

The table inside is called:

```text
earthquakes
```

Table schema:

```sql
CREATE TABLE earthquakes (
    event_id TEXT PRIMARY KEY,
    earthquake_time TIMESTAMP,
    place TEXT,
    type TEXT,
    magnitude DOUBLE PRECISION,
    file_name TEXT,
    extracted_at TIMESTAMP
);
```

## Upsert Logic

The pipeline uses PostgreSQL upsert logic:

```sql
ON CONFLICT (event_id) DO UPDATE
```

This means:

```text
New event_id      → insert new row
Existing event_id → update existing row
```

This prevents duplicate earthquake events and allows existing records to be refreshed if the API data changes (due to a revision for example).

## CSV Output

The script also writes a daily CSV snapshot:

```text
earthquake_YYYY_MM_DD.csv
```

If the script is run multiple times on the same day, the CSV file for that day is overwritten.

## Port Configuration

PostgreSQL normally uses port `5432`. In this project, Docker exposes PostgreSQL on laptop port `5433`:

```yaml
ports:
  - "5433:5432"
```

This avoids conflicts with other local PostgreSQL instances.

Python connects using:

```env
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5433
```

pgAdmin runs inside Docker and connects to PostgreSQL using:

```text
Host: postgres
Port: 5432
```

## How to Run

Start PostgreSQL and pgAdmin with Docker Compose before running the pipeline:

```bash
docker compose up -d
```

Then run the Python script in your IDE or use PowerShell:

```bash
python "REST API earthquake.py"
```

The script writes a daily CSV snapshot and then attempts to load the data into PostgreSQL.

If Docker/PostgreSQL is not running, the CSV output can still be created, but the PostgreSQL load will be skipped.

After running the script, check the PostgreSQL table:

```sql
SELECT *
FROM earthquakes
LIMIT 10;
```

To stop the Docker containers:

```bash
docker compose down
```


## Issues Encountered

One issue was a CSV permission error:

```text
PermissionError: [Errno 13] Permission denied
```

This happened when the CSV file was still open while Python tried to overwrite it.

Another issue was a PostgreSQL port conflict. Python initially connected to the wrong PostgreSQL instance on port `5432`. Changing the Docker laptop-side port to `5433` solved this.

## Future improvement possibilities

* Add automated scheduling
* More error handling and tests
