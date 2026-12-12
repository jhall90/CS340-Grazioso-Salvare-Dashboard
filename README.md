# Grazioso Salvare Animal Shelter Dashboard

Originally built for CS 340: Advanced Programming Concepts at Southern New Hampshire University and enhanced for the CS 499 Capstone in the databases category. The original version is preserved at the [v1.0-original tag](https://github.com/jhall90/CS340-Grazioso-Salvare-Dashboard/tree/v1.0-original), and the final version with instructor feedback applied is at the [v2.1-final tag](https://github.com/jhall90/CS340-Grazioso-Salvare-Dashboard/tree/v2.1-final).

## Overview

A Python dashboard that helps Grazioso Salvare find shelter dogs suited for search-and-rescue training. It reads Austin Animal Center outcome data from MongoDB and displays it with rescue filters, a paged data table, a breed distribution chart, and a location map.

- **CRUD_Python_Module.py**: the `AnimalShelter` class that wraps PyMongo, including safe update and delete, atomic record numbers, paging, aggregation, and config-based connections.
- **ProjectTwoDashboard.ipynb**: the Dash 3 dashboard.
- **test_CRUD_safety.py**: unit tests for the CRUD module, the validator, the unique indexes, and the read-only user.
- **migrate_rec_num.py**, **clean_data.py**, **create_validator.py**, **seed_rescue_profiles.py**, **create_indexes.py**: setup and maintenance scripts, described below.
- **db_config.example.ini**: template for the connection settings file.
- **aac_shelter_outcomes.csv**: the dataset (10,000 records).

## What changed in the enhancement

**Indexes.** A compound index on `animal_type`, `sex_upon_outcome`, `breed`, and `age_upon_outcome_in_weeks` supports the rescue filters, with the equality fields first and the age range last. `create_indexes.py` compares each filter as a forced collection scan against the indexed plan:

| Rescue | Docs examined before | Docs examined after | Returned |
|---|---|---|---|
| Water | 10,000 | 17 | 17 |
| Mountain | 10,000 | 13 | 13 |
| Disaster | 10,000 | 16 | 16 |

Unique indexes on `rec_num` and on `animal_id` + `datetime` let the database itself refuse duplicate records. `animal_id` alone is not unique, because 138 animals have more than one outcome, so the unique key is the outcome event.

**Record numbers.** The CSV import stored record numbers under a blank field name (`""`). `migrate_rec_num.py` moved all 10,000 into a real `rec_num` field. New records get their numbers from a `counters` collection with an atomic `find_one_and_update` and `$inc`, which replaces sorting the whole collection on every insert and removes the race condition where two inserts could get the same number. A list of documents reserves its numbers in one call and is inserted with `insert_many`. Numbers can have gaps if an insert fails after reserving one, which is expected for counters.

**Data validation.** A `$jsonSchema` validator requires the core fields and checks types, the `animal_id` format, allowed values for `animal_type` and `sex_upon_outcome`, and coordinate ranges. Its dry run found three problems in the original data. Two records had no `outcome_type` (left optional, since the real value is unknown), 18 names had been imported as numbers (converted back to text), and one cat had a negative age because its birth date was after its outcome date (set to 0 weeks to match the source's own "0 years"). Both records without an outcome type are bats, so they never match a rescue filter, and the unfiltered table shows their outcome type as an empty cell instead of a made-up value.

**Safe update and delete.** `update()` and `delete()` refuse an empty query unless the caller passes `confirm_all=True`, and `update()` requires update operators such as `$set`.

**Rescue profiles.** The breeds, sex, and age ranges for each rescue type live in a `rescue_profiles` collection. The dashboard builds its filter buttons and queries from it, so a new rescue type is a new document instead of a code change.

**Paging and aggregation.** The dashboard no longer loads every record into pandas at startup. The table asks MongoDB for one sorted page at a time, and the pie chart's breed counts come from an aggregation pipeline (`$match`, `$group`, `$sort`, `$limit`), with breeds outside the top 15 grouped into one slice.

**Least privilege and authentication.** Three users with separate roles (below), connection settings loaded and validated from `db_config.ini`, which is kept out of Git, and passwords read from environment variables. Connections fail immediately with a clear error if the login is wrong. With authorization turned on, `test_reader_cannot_write` confirms the dashboard user cannot write. The same test fails when authorization is off.

**Cleanup.** Moved to Dash 3 (`jupyter_dash` is deprecated), removed unused imports and template comments, and the logo file is now closed after reading.

## Requirements

- Python 3.10 or later
- MongoDB Community Server on `localhost:27017`
- MongoDB Compass (or `mongosh` and the MongoDB Database Tools)

## Setup

### 1. Create a virtual environment and install packages

```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Import the data

Create a database named `aac` with a collection named `animals`, then import `aac_shelter_outcomes.csv`.

**Using Compass:** open the `animals` collection, choose **Add Data > Import JSON or CSV file**, and select the CSV. Make sure `age_upon_outcome_in_weeks`, `location_lat`, and `location_long` are set to **Double**.

**Using the command line:**

```
mongoimport --db aac --collection animals --type csv --headerline --file aac_shelter_outcomes.csv
```

### 3. Create the database users

In `mongosh` (or the shell in Compass), using a different password for each:

```
use admin
db.createUser({ user: "grazioso_admin", pwd: "adminPassword", roles: [ "userAdminAnyDatabase", "dbAdminAnyDatabase", "readWriteAnyDatabase" ] })
db.createUser({ user: "aacuser", pwd: "appPassword", roles: [ { role: "readWrite", db: "aac" } ] })
db.createUser({ user: "aacreader", pwd: "readerPassword", roles: [ { role: "read", db: "aac" } ] })
```

| User | Role | Used by |
|---|---|---|
| `grazioso_admin` | user and schema administration | Compass, `create_validator.py` |
| `aacuser` | `readWrite` on `aac` | CRUD operations, scripts, tests |
| `aacreader` | `read` on `aac` | the dashboard |

### 4. Configure the connection

```
Copy-Item db_config.example.ini db_config.ini
```

`db_config.ini` is listed in `.gitignore`. It holds the host, port, database, and username for each role, and the name of the environment variable that holds each password. Passwords never go in the file. Set them for the current terminal session:

```
$env:AAC_ADMIN_PASS = Read-Host "grazioso_admin password"
$env:AAC_PASS = Read-Host "aacuser password"
$env:AAC_READER_PASS = Read-Host "aacreader password"
```

### 5. Prepare the database

Run these in order. The migration, cleanup, and validator scripts do a dry run by default and only change data with `--apply`.

```
python migrate_rec_num.py --apply
python clean_data.py --apply
python create_validator.py --apply
python seed_rescue_profiles.py
python create_indexes.py
```

### 6. Turn on authentication

Add this to `mongod.cfg` (for example `C:\Program Files\MongoDB\Server\8.3\bin\mongod.cfg`), replacing the `#security:` line if there is one:

```yaml
security:
  authorization: enabled
```

Then restart the service from an administrator PowerShell:

```
Restart-Service MongoDB
```

Compass now needs a login. Connect with **Username/Password**, user `grazioso_admin`, and authentication database `admin`.

### 7. Run the tests

```
python -m unittest test_CRUD_safety -v
```

All 14 tests should pass. They cover empty-query protection for update and delete, atomic record numbering, duplicate prevention through the unique index, schema validation, rescue profiles, server-side paging, the breed aggregation, and the read-only user. `test_reader_cannot_write` is skipped if `AAC_READER_PASS` is not set. The validator and duplicate tests print the rejection message from MongoDB, which is expected.

### 8. Run the dashboard

```
jupyter notebook ProjectTwoDashboard.ipynb
```

Run the cell, then open the link it prints (usually `http://127.0.0.1:8050/`).

## Known limitations and future work

- Paging uses `skip` and `limit`, which slows down on very deep pages of a large collection. Range-based paging on `rec_num` would scale better.
- Sorting the unfiltered table by a column other than `rec_num` sorts in memory, since only the rescue filter fields are indexed.
- The `animal_type` and `sex_upon_outcome` allowed values are fixed in the validator and would need updating if the shelter adds new categories.
- The tests run against the live `aac` database and clean up after themselves. A separate test database would isolate them completely.
- The numbering test confirms sequential numbers but does not simulate two inserts at the same moment.
- The connection is local only, with no TLS, which fits a single-machine setup but would need to change for a hosted deployment.