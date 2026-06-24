import os
import boto3
from dotenv import load_dotenv

def test_aws_connection()->bool:

    load_dotenv()

    access_key = os.getenv('AWS_ACCESS_KEY_ID')
    secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
    region = os.getenv('AWS_DEFAULT_REGION')
    bucket_name = os.getenv('AWS_BUCKET_NAME')

    print('Test information')
    print(f'Region: {region}')
    print(f'Bucket name: {bucket_name}\n')

    try:

        s3 = boto3.client(
            's3',
            aws_access_key_id = access_key,
            aws_secret_access_key = secret_key,
            region_name = region
        )

        buckets = s3.list_buckets()
        print(f'Connected!. You have {len(buckets['Buckets'])} s3 bucket\n')


        return True
    except Exception as e:
        
        print(f'Connection failed :{e}')
        print('Check your .env file or aws credentials\n')
        return False
    

if __name__=='__main__':
    check = test_aws_connection()