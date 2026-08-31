import os
import datetime
import tempfile

import pandas as pd

def dowload_data_from_s3(s3, bucket_name: str) -> dict:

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

def transform_data(
        datasets: dict[str, pd.DataFrame]
    ) -> dict[str, pd.DataFrame]:

    processes = {}

    if "customers" in datasets:
        customers = datasets["customers"].copy()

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

    if "products" in datasets:
        products = datasets["products"].copy()

        products["name"] = products["name"].str.strip()

        products["price"] = pd.to_numeric(
            products["price"],
            errors='coerce'
        )

        products["price_category"] = pd.cut(
            products["price"],
            bins=[0, 50, 150, 500, float("inf")],
            labels=["Budget", "Mid-range", "Premium", "Luxury"]
        )

        processes["products_clean"] = products

        print(f"Processed products: {len(products)} records")

    if "orders" in datasets:
        orders = datasets["orders"].copy()

        orders["order_date"] = pd.to_datetime(orders["order_date"])

        orders["total_amount"] = pd.to_numeric(
            orders["total_amount"],
            errors='coerce'
        )

        orders["order_month"] = orders["order_date"].dt.month
        orders["order_year"] = orders["order_year"].dt.year

        processes["orders_clean"] = orders

        print(f"Processed orders: {len(orders)} records")

    if "order_items" in datasets:
        order_items = datasets["order_items"].copy()

        order_items["quantity"] = pd.to_numeric(
            order_items["quantity"],
            errors='coerce'
        )
        order_items["unit_price"] = pd.to_numeric(
            order_items["unit_price"],
            errors='coerce'
        )

        order_items["total_price"] = (
            order_items["quantity"] * order_items["unit_price"]
        )

        processes["order_items_clean"] = order_items

        print(f"Processed order_items: {len(order_items)} records")

    if "reviews" in datasets:
        reviews = datasets["reviews"].copy()

        reviews["review_date"] = pd.to_datetime(reviews["review_date"])

        reviews["rating"] = pd.to_numeric(
            reviews["rating"],
            errors='coerce'
        )

        reviews["rating_category"] = reviews["rating"].apply(
            lambda x : "Excellent" if x >= 4.5 else
                "Good" if x >= 3.5 else
                "Average" if x >= 2.5 else "Poor"
        )

        processes["reviews_clean"] = reviews

        print(f"Processed reviews: {len(reviews)} records")

    return processes
        
def format_email(email: str) -> str:
    local, separator, domain = email.strip().partition("@")

    if not separator:
        return local

    return f"{local}{separator}{domain.lower()}"