"""
Download public IFRC GO events and appeals and upload them to S3.
"""

# Imports

import logging

from monty_tool.boto3_utils.s3_utils import get_bucket, upload_object
from monty_tool.go_api import pull_go_resource
from monty_tool.tools.resources import get_env_bucket_name, get_env_bucket_prefix


# Logging

logger = logging.getLogger(__name__)


# Entrypoin

def main():
    logging.basicConfig(level=logging.INFO)
    bucket_name = get_env_bucket_name()
    prefix = get_env_bucket_prefix()
    bucket = get_bucket(bucket_name)

    for resource in ('event', 'appeal'):
        logger.info(f"Pulling GO {resource} records ...")
        path = pull_go_resource(resource)
        key = f"{prefix}go/{path.name}"
        upload_object(bucket, path, key)
        logger.info(f"Uploaded s3://{bucket_name}/{key}")


if __name__ == "__main__":
    main()
