import os
import tempfile
from datetime import datetime

import pandas as pd
import boto3
from dotenv import load_dotenv

def processed_ecommerce_data():
    """Download, process and upload e-commerce data"""

    print("Start data processing... ")

    load_dotenv()
    bucket_name = os.getenv("AWS_BUCKET_NAME")
    region = os.getenv("AWS_DEFAULT_REGION")

    if not bucket_name: 
        print(f"ERROR: AWS_BUCKET_NAME not found in .env file")
        return False

    print(f"Processed data from bucket: {bucket_name}")

    try:
        # Create s3 client
        s3 = boto3.client("s3",region_name=region)

        # Dowload from s3
        print("Downloading data from S3...")
        datasets = dowload_data_from_s3(s3,bucket_name)

        # Clean and transform data
        print("Clean and transforming data...")
        processed_data = transform_data(datasets)

        # Create business metrics
        print("Creating business metrics...")
        business_metrics = create_business_metrics(processed_data)

        # Upload processed data back to S3
        print("Uploading processed data back to S3")
        success = upload_processed_data(
            s3,
            bucket_name,
            processed_data,
            business_metrics
        )

        if success:
            print("\nSUCCESS: Data processing pipeline completed")
            return True
        else:
            print("\nERROR: Failed to upload processed data")
            return False

    except Exception as ex:
        print(f"\nERROR: Error occur on data processing: {ex}")
        return False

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

            s3_key = f"raw_data/{file}"
            local_path = os.path.join(tempfile.gettempdir(),file)

            s3.download_file(bucket_name, s3_key, local_path)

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
            (datetime.now() - customers["date_of_birth"]).dt.days // 365
        )

        customers["age_groups"] = pd.cut(
            customers["age"],
            bins=[0, 25, 35, 50, 65, 100],
            labels=["18-25", "26-35", "36-50", "51-65", "65+"]
        )

        processes["customers_clean"] = customers

        print(f"Processed customers: {len(customers)} records")

    if "products" in datasets:
        products = datasets["products"].copy()

        products["product_name"] = products["product_name"].str.strip()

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
        orders["order_year"] = orders["order_date"].dt.year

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

    if not isinstance(email,str):
        return email
    
    local, separator, domain = email.strip().partition("@")

    if not separator:
        return local

    return f"{local}{separator}{domain.lower()}"

def create_business_metrics(
        processed_datasets: dict[str, pd.DataFrame]
    ) -> dict[str,pd.DataFrame]:
    metrics = {}

    if "customers_clean" in processed_datasets \
        and "orders_clean" in processed_datasets:

        customers = processed_datasets["customers_clean"]
        orders = processed_datasets["orders_clean"]

        customers_metrics = orders.groupby("customer_id").agg({
            "total_amount": ["sum", "count", "mean"],
            "order_date": ["min", "max"]
        }).round(2)

        customers_metrics.columns = [
            "total_spent",
            "order_count", 
            "avg_order_value",
            "first_order",
            "last_order"
        ]

        customers_metrics = customers_metrics.reset_index()

        customers_metrics = customers_metrics.merge(
            customers[["customer_id", "age_groups"]]
        )

        metrics["customer_metrics"] = customers_metrics

        print(f"Created customer metrics: {len(customers_metrics)} customers")

    if "products_clean" in processed_datasets \
        and "order_items_clean" in processed_datasets:

        products = processed_datasets["products_clean"]
        order_items = processed_datasets["order_items_clean"]

        products_metrics = order_items.groupby("product_id").agg({
            "quantity":"sum",
            "total_price":"sum",
            "order_id":"count"
        }).round(2)

        products_metrics.columns = [
            "total_quantity_sold",
            "total_revenue",
            "number_of_orders"
        ]

        products_metrics = products_metrics.reset_index()

        products_metrics = products_metrics.merge(
            products[["product_id","product_name","category","price"]],
            on="product_id"
        )

        metrics["product_metrics"] = products_metrics

        print(f"Created products metrics: {len(products_metrics)} products")

    if "orders_clean" in processed_datasets:
        orders = processed_datasets["orders_clean"]

        monthly_sales = orders.groupby(["order_year","order_month"]).agg({
            "total_amount":"sum",
            "order_id":"count"
        }).round(2)

        monthly_sales.columns = [
            "total_revenue",
            "order_count"
        ]

        monthly_sales = monthly_sales.reset_index()

        metrics["monthly_sales"] = monthly_sales

        print(f"Created orders metrics: {len(monthly_sales)} monthly")

    return metrics

def upload_processed_data(
        s3,
        bucket_name: str,
        processed: dict[str,pd.DataFrame], 
        metrics: dict[str,pd.DataFrame]
    ) -> bool:

    upload_count = 0
    total_file = len(processed) + len(metrics)
    print(total_file)

    # Upload processed datasets
    for dataset_name, df in processed.items():
        try:

            # Save a temporary csv file
            local_path = os.path.join(
                tempfile.gettempdir(),
                f"{dataset_name}.csv"
            )
            df.to_csv(local_path, index=False)

            # Upload to s3
            s3_key = f"processed/{dataset_name}.csv"

            s3.upload_file(
                local_path,
                bucket_name,
                s3_key
            )

            print(f"Uploaded {dataset_name}: {len(df)} records")
            upload_count += 1

            # Clean up temp path
            os.remove(local_path)
        except Exception as ex:
            print(f"Failed to upload {dataset_name}: {ex}")

    # Upload business metrics
    for metric_name, df in metrics.items():
        try:

            # Save a temporary csv file
            local_path = os.path.join(
                tempfile.gettempdir(),
                f"{metric_name}.csv"
            )
            df.to_csv(local_path, index=False)

            # Upload to s3
            s3_key = f"processed/metrics/{metric_name}.csv"

            s3.upload_file(
                local_path,
                bucket_name,
                s3_key
            )

            print(f"Uploaded {metric_name}: {len(df)} records")
            upload_count += 1

            # Clean up temp path
            os.remove(local_path)
        except Exception as ex:
            print(f"Failed to upload {metric_name}: {ex}")

    print(upload_count)
    print(total_file)
    return upload_count == total_file


if __name__ == "__main__":
    success = processed_ecommerce_data()

    if success:
        print("\nOrchestration with Perfect")
    else: 
        print("Fix errors and try again")