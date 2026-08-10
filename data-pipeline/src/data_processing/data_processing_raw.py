import os
import datetime
import tempfile
from pathlib import Path

import boto3
import pandas as pd
from dotenv import load_dotenv

def dowload_data_from_bucket(s3, bucket_name: str) -> dict:

    datasets = {}

    data_files = [
        "customers.csv",
        "products.csv",
        "orders.csv",
        "order_items.csv",
        "reviews.csv"
    ]

    for file in data_files:

        try:
            print(f"Downloading {file}...")

            s3_key = f"raw-data/{file}"
            local_path = os.path.join(tempfile.gettempdir(),file)

            s3.dowload_file(bucket_name, s3_key, local_path)

            df = pd.read_csv(local_path)
            dataset_name = file.replace(".csv","")
            
            datasets[dataset_name] = df

            print(f"Loaded {dataset_name}: {len(df)} records")
            os.remove(local_path)

        except Exception as e:
            print(f"Failed to download {file}: {e}")

    return datasets

def transform_data(datasets: dict[str, pd.DataFrame]):

    processes = {}

    if "customers" in datasets:
        customers = datasets["customers"]

        customers["email"] = customers["email"].apply(format_email)

        customers["date_of_birth"] = pd.to_datetime(
            customers["date_of_birth"]
        )
        
        customers["registration_date"] = pd.to_datetime(
            customers["registration_date"]
        )

        customers["age"] = (
            datetime.now() - customers["date_of_birth"].dt.days // 365
        )

        customers["age_groups"] = pd.cut(
            customers["age"],
            bins=[0, 25, 35, 50, 65, 100],
            labels=["18-25", "26-35", "36-50", "51-65", "65+"]
        )

        processes["customer_clean"] = customers

        print(f"Processed customers: {len(customers)} records")


        
def format_email(email: str) -> str:
    local, separator, domain = email.strip().partition("@")

    if not separator:
        return local

    return f"{local}{separator}{domain.lower()}"