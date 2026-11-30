# Cloud Backup & Recovery System

## Project Overview
A cloud-based backup and recovery system built using AWS services and Python.

The system automatically backs up files stored in an Amazon S3 source bucket to a separate destination bucket. It supports restoring files from a selected backup and verifies file integrity using SHA-256 checksums.

## AWS Services Used
- **Amazon S3:** Stores source files and backup copies.
- **AWS Lambda:** Executes backup and restore operations using Python.
- **Amazon EventBridge Scheduler:** Triggers daily automated backups.
- **Amazon CloudWatch:** Monitors Lambda execution errors.
- **Amazon SNS:** Sends email notifications when backup function errors occur.
- **AWS IAM:** Controls permissions for the Lambda function.

## Key Features
- Automated daily backups.
- Timestamped backup folders.
- File restoration from a selected backup.
- SHA-256 file integrity verification.
- File-size verification.
- Backup prefix validation during restore.
- Error monitoring and email alerts.
- S3 versioning and server-side encryption.

## Architecture
The system uses Amazon S3 for source and backup storage. AWS Lambda performs backup and restore operations. EventBridge Scheduler triggers daily backups, while CloudWatch monitors execution errors and sends notifications through SNS.
![Cloud Backup Architecture](architecture.png)

## Testing
The following tests were performed:
- Successful backup operation.
- Successful file restoration.
- Restore rejection for an invalid backup prefix.
- File-size verification.
- SHA-256 integrity verification during backup.
- Lambda failure monitoring and SNS email notification.

## Security
- S3 Block Public Access is enabled.
- S3 buckets use server-side encryption (SSE-S3).
- S3 versioning is enabled.
- Lambda uses an IAM execution role with defined permissions.
- The Lambda role does not have object deletion permission.

## Current Limitations
- S3 Object Lock is not enabled.
- Restoring a backup overwrites objects with matching keys.
- The system does not automatically remove files that are absent from the selected backup.
- No backup retention or automatic cleanup policy is configured.
- Objects larger than 5 GB require multipart copy support, which is not currently implemented.
- SHA-256 checksums are calculated during operations and are not stored in a persistent checksum manifest.

## Project Status
Core backup, restore, scheduling, integrity verification, and failure-alert functionality have been implemented. Further testing and improvements are planned.

## Author
Mohammed Adham Elamida

## Technologies
Python | AWS Lambda | Amazon S3 | EventBridge Scheduler | CloudWatch | SNS | IAM