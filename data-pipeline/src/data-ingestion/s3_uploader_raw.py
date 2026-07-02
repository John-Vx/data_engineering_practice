import os
import boto3
from pathlib import Path
from dotenv import load_dotenv

def upload_data_to_s3():
    """Upload data from /data/raw to s3 bucket"""

    print("Starting data update to S3...")

    #Load environment variable
    load_dotenv()

    bucket_name = os.getenv('AWS_BUCKET_NAME')
    region = os.getenv('AWS_DEFAULT_REGION','us-east-1')

    if not bucket_name:
        print(f'ERROR: AWS_BUCKET_NAME not found in env file')
        return
    
    print(f"Bucket: {bucket_name}")
    print(f"Region: {region}")

    try:
        s3=boto3.client(
            's3',
            region_name=region
        )

        try:
            s3.head_bucket(Bucket=bucket_name)
            print(f"Bucket name {bucket_name} exists")
        
        except:
            print("Create bucket name")

            if region == "us-east-1":

                s3.create_bucket(Bucket=bucket_name)

            else:
                s3.create_bucket(
                    Bucket=bucket_name,
                    CreateBucketConfiguration={'LocalConstraint':region}
                )

            print("Bucket created !")

    except:
        pass