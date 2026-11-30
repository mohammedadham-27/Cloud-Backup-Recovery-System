
import boto3
import os
import logging
import re
import hashlib
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

SOURCE_BUCKET = os.environ["SOURCE_BUCKET"]
BACKUP_BUCKET = os.environ["BACKUP_BUCKET"]

s3 = boto3.client("s3")


def lambda_handler(event, context):
    action = event.get("action", "backup")

    try:
        if action == "backup":
            return create_backup()

        elif action == "restore":
            backup_prefix = event.get("backup_prefix")

            if not backup_prefix:
                raise ValueError("backup_prefix is required for restore")

            return restore_backup(backup_prefix)

        else:
            raise ValueError("Invalid action. Use backup or restore.")

    except Exception:
        logger.exception("Operation failed")
        raise


def calculate_sha256(bucket, key):
    response = s3.get_object(
        Bucket=bucket,
        Key=key
    )

    body = response["Body"]
    sha256 = hashlib.sha256()

    try:
        for chunk in body.iter_chunks(chunk_size=1024 * 1024):
            if chunk:
                sha256.update(chunk)
    finally:
        body.close()

    return sha256.hexdigest()


def verify_file_integrity(
    source_bucket,
    source_key,
    destination_bucket,
    destination_key
):
    source_hash = calculate_sha256(
        source_bucket,
        source_key
    )

    destination_hash = calculate_sha256(
        destination_bucket,
        destination_key
    )

    if source_hash != destination_hash:
        raise ValueError(
            f"SHA256 checksum mismatch: {source_key}"
        )

    source_size = s3.head_object(
        Bucket=source_bucket,
        Key=source_key
    )["ContentLength"]

    destination_size = s3.head_object(
        Bucket=destination_bucket,
        Key=destination_key
    )["ContentLength"]

    if source_size != destination_size:
        raise ValueError(
            f"File size mismatch: {source_key}"
        )

    logger.info(
        "Integrity verified: %s | SHA256: %s",
        source_key,
        source_hash
    )

    return source_hash


def create_backup():
    timestamp = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d_%H-%M-%S"
    )

    copied_files = 0
    verified_files = 0

    paginator = s3.get_paginator("list_objects_v2")

    for page in paginator.paginate(Bucket=SOURCE_BUCKET):
        for obj in page.get("Contents", []):
            source_key = obj["Key"]

            backup_key = f"backups/{timestamp}/{source_key}"

            s3.copy_object(
                Bucket=BACKUP_BUCKET,
                Key=backup_key,
                CopySource={
                    "Bucket": SOURCE_BUCKET,
                    "Key": source_key
                }
            )

            copied_files += 1

            verify_file_integrity(
                SOURCE_BUCKET,
                source_key,
                BACKUP_BUCKET,
                backup_key
            )

            verified_files += 1

            logger.info("Backed up: %s", source_key)

    logger.info(
        "Backup completed. Files copied: %s, Verified: %s",
        copied_files,
        verified_files
    )

    return {
        "statusCode": 200,
        "action": "backup",
        "files_copied": copied_files,
        "files_verified": verified_files,
        "backup_prefix": f"backups/{timestamp}/"
    }


def restore_backup(backup_prefix):

    if (
        not isinstance(backup_prefix, str)
        or not re.fullmatch(
            r"backups/\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}/",
            backup_prefix
        )
    ):
        raise ValueError("Invalid backup prefix")

    restored_files = 0
    verified_files = 0

    paginator = s3.get_paginator("list_objects_v2")

    for page in paginator.paginate(
        Bucket=BACKUP_BUCKET,
        Prefix=backup_prefix
    ):
        for obj in page.get("Contents", []):
            backup_key = obj["Key"]

            if backup_key.endswith("/"):
                continue

            original_key = backup_key[len(backup_prefix):]

            if not original_key:
                continue

            s3.copy_object(
                Bucket=SOURCE_BUCKET,
                Key=original_key,
                CopySource={
                    "Bucket": BACKUP_BUCKET,
                    "Key": backup_key
                }
            )

            restored_files += 1

            verify_file_integrity(
                BACKUP_BUCKET,
                backup_key,
                SOURCE_BUCKET,
                original_key
            )

            verified_files += 1

            logger.info("Restored: %s", original_key)

    if restored_files == 0:
        raise ValueError(
            "No backup files found for the supplied prefix"
        )

    logger.info(
        "Restore completed. Files restored: %s, Verified: %s",
        restored_files,
        verified_files
    )

    return {
        "statusCode": 200,
        "action": "restore",
        "files_restored": restored_files,
        "files_verified": verified_files,
        "restored_from": backup_prefix
    }
