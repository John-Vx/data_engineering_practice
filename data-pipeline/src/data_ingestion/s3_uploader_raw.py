import os
from pathlib import Path

import boto3
from dotenv import load_dotenv

def upload_data_to_s3() -> bool:
    """Upload data from /data/raw to s3 bucket"""
    print("Starting data update to S3...")

    # Load environment variable
    bucket_name, region = load_variable()

    if not bucket_name:
        print(f'ERROR: AWS_BUCKET_NAME not found in env file')
        return False
    
    print(f"Bucket: {bucket_name}")
    print(f"Region: {region}")

    # Configuration credentials
    s3 = boto3.client(
        's3',
        region_name=region
    )

    # Create bucket
    if create_bucket_if_not_exists(s3, bucket_name, region):
        print("Bucket created")
    else:
        print("Error occurs in create process")
        return False
    

    data_folder = get_path_of_data_folder()

    if not is_data_folder_exists(data_folder):
        print(f"ERROR: Data folder not found")
        print("Make sure you have data/raw with csv files")
        return False
    
    # Get list of data folder
    csv_files = get_list_of_data_folder(data_folder)

    if not csv_files:
        print(f"Not found files to upload")
        return False

    # Upload each file
    success = upload(s3, bucket_name, csv_files)

    if not success: 
        print(f"ERROR: Upload half successful !")
        return False
    
    print("Upload successfully !")
    return True
    
    
def get_env(name_env: str, default: str = None):
    return os.getenv(name_env) if not None else default


def load_variable() -> tuple:
    load_dotenv()

    bucket_name = get_env('AWS_BUCKET_NAME')
    region = get_env('AWS_DEFAULT_REGION','us-east-1')

    return bucket_name, region

def create_bucket_if_not_exists(s3, bucket_name, region) -> bool:

    try:
        s3.head_bucket(Bucket=bucket_name)
        print(f"Bucket {bucket_name} exists ")
        return True
    except s3.exceptions.ClientError as err:
        print("Create bucket")

        if region == "us-east-1":
            s3.create_bucket(Bucket=bucket_name)
        else: 
            s3.create_bucket(
                Bucket=bucket_name,
                CreateBucketConfiguration={'LocationConstraint': region}
            )
        return True
    
    except Exception as e:
        print(f"Error: {e}")
        return False

def is_data_folder_exists(data_folder:Path):
    return data_folder.exists()

def get_path_of_data_folder()->Path:
    project_root = Path(__file__).resolve().parents[3]
    data_folder = project_root/"data"/"raw"
    return data_folder 

def get_list_of_data_folder(data_folder:Path) -> list:
    csv_files=list(data_folder.glob("*.csv"))

    if not csv_files:
        return []
    print(f"Found {len(csv_files)} files to upload...")

    return csv_files

def upload(s3, bucket_name: str, files: list[Path]) -> bool:
    """Upload process"""
    upload_count = 0

    for file in files:
        s3_key = f"raw_data/{file.name}"
        print(f"Uploading {file.name}...")
    
        try:
            s3.upload_file(
                str(file),
                bucket_name,
                s3_key
            )
            print(f"SUCCESS: Upload to s3: /{bucket_name}/{s3_key}")
            upload_count += 1

        except Exception as upload_error:
            print(f"ERROR: Failed to upload {file.name}: {upload_error}")

    if upload_count == len(files):
        print(f"SUCCESS: All {upload_count} files uploaded")
        return True
    else:
        print(f"\nPartial success: {upload_count / len(files)} files + \
            uploaded")
        
        return False

def verify_upload() -> bool:
    print("\nVerifying upload...")

    bucket_name, region = load_variable()

    try:
        s3 = boto3.client(
            's3',
            region_name=region
        )

        response = get_response(s3, bucket_name)

        if "Contents" not in response:
            print("ERROR: No files found in bucket")
            return False
        
        files = response["Contents"]
        print(f"Found {len(files)} files in s3")
        
        total_size_mb = get_total_size_mb(files)

        print(f"Total data size: {total_size_mb:.2f} MB")
        print("Upload verification complete !") 
        return True
    except Exception as e:
        print(f"Verification faled: {e}")
        return False

def get_response(s3, bucket_name: str, prefix: str = "raw_data/"):
    return s3.list_objects_v2(
        Bucket=bucket_name,
        Prefix=prefix
    )

def get_total_size_mb(files):
    total_size_mb = 0

    for file in files:
        size_mb = file['Size'] / (1024 ** 2)
        total_size_mb += size_mb
        print(f"{file["Key"]} ({size_mb:.2f} MB)")

    return total_size_mb

if __name__ == "__main__":
    # Run upload
    success = upload_data_to_s3()

    if success:
        verify_upload()