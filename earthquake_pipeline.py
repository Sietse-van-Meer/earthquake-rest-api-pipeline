#Challenge 1: Make a REST API to retrieve earthquake data.
import requests
from datetime import datetime, timedelta
import os
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from pathlib import Path

#Database connection
def get_database_engine():
    env_path = Path(__file__).with_name(".env")
    load_dotenv(dotenv_path=env_path)

    user = os.getenv("POSTGRES_USER")
    password = os.getenv("POSTGRES_PASSWORD")
    host = os.getenv("POSTGRES_HOST")
    port = os.getenv("POSTGRES_PORT")
    database = os.getenv("POSTGRES_DB")

    connection_string = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{database}"

    return create_engine(connection_string)

def load_earthquakes_to_postgres(df, engine):
    upsert_query = """
    INSERT INTO earthquakes (
        event_id,
        earthquake_time,
        place,
        type,
        magnitude,
        file_name,
        extracted_at
    )
    VALUES (
        :event_id,
        :earthquake_time,
        :place,
        :type,
        :magnitude,
        :file_name,
        :extracted_at
    )
    ON CONFLICT (event_id) DO UPDATE SET
        earthquake_time = EXCLUDED.earthquake_time,
        place = EXCLUDED.place,
        type = EXCLUDED.type,
        magnitude = EXCLUDED.magnitude,
        file_name = EXCLUDED.file_name,
        extracted_at = EXCLUDED.extracted_at;
    """

    #We want dictionaries
    records = df.to_dict(orient="records")

    #Open db and upsert. Text(upsert_query shows SQLAlechemy that code is SQL string.)
    with engine.begin() as connection:
        result = connection.execute(text(upsert_query), records)

    print(f"Rows inserted or updated in PostgreSQL: {result.rowcount}")


#This data 
def process_earthquake_data():
    today_date = datetime.now()
    date_15_days_ago = today_date - timedelta(days=15)
    start_time = date_15_days_ago.strftime('%Y-%m-%d')
    end_time = today_date.strftime('%Y-%m-%d')

    # Read all about the dataset: https://earthquake.usgs.gov/fdsnws/event/1/
    # API endpoint
    url = f"https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&starttime={start_time}&endtime={end_time}"

    # Send a GET request to API
    response = requests.get(url, timeout=30)

    # If successful
    if response.status_code == 200:
        # Now we make a JSON example, but this part is always different
        data = response.json()
        features = data['features']
        earthquakes = []

        date = today_date.strftime('%Y_%m_%d')

        filename = f"C:/Users/chess/Documents/Challenges/APIs/earthquake_{date}.csv"

        for feature in features:
            properties = feature['properties']

            # Timestamps are not human friendly, so we also make an 'earthquake_time'
            earthquake_time = pd.to_datetime(properties['time'], unit='ms')

            earthquake = {
                "event_id": feature["id"],
                "earthquake_time": earthquake_time,
                "place": properties["place"],
                "type": properties["type"],
                "magnitude": properties["mag"],
                "file_name": filename,
                "extracted_at": today_date
            }

            earthquakes.append(earthquake)

        df = pd.DataFrame(earthquakes)

        # Output to CSV
        df.to_csv(filename, sep=';', encoding='utf-8', index=False)

        print(f"The file written has {len(df)} rows")

        # Try to load to PostgreSQL. If Docker/PostgreSQL is not running, skip it.
        try:
            engine = get_database_engine()
            load_earthquakes_to_postgres(df, engine)
        except Exception as error:
            print(f"PostgreSQL load skipped because of error: {error}")

        return df

    # If not successful
    else:
        print(f"Something went wrong chief. Status code: {response.status_code}")
        return None
    

#This runs the function. Currently, it makes a new file if it is a new day. 
#If you run the code again on the same day, the old file will be overwritten.
process_earthquake_data()

