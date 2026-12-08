"""
Tests for uploading IFRC GO resources to the configured S3 location.
"""

# Imports

from pathlib import Path
from unittest.mock import Mock, call

from monty_tool.tools import update_go_data


# Tests

def test_uploads_both_resources(monkeypatch):
    """
    Check that events and appeals are uploaded to the configured S3 location.
    """
    bucket = Mock()
    get_bucket = Mock(return_value=bucket)
    upload = Mock()
    monkeypatch.setattr(
        update_go_data, "pull_go_resource", lambda resource: Path(f"{resource}.jsonl.gz")
    )
    monkeypatch.setattr(update_go_data, "get_bucket", get_bucket)
    monkeypatch.setattr(update_go_data, "upload_object", upload)
    monkeypatch.setenv("AWS_BUCKET", "test-bucket")
    monkeypatch.setenv("AWS_BUCKET_PREFIX", "team/")

    update_go_data.main()

    get_bucket.assert_called_once_with("test-bucket")
    assert upload.call_args_list == [
        call(bucket, Path("event.jsonl.gz"), "team/go/event.jsonl.gz"),
        call(bucket, Path("appeal.jsonl.gz"), "team/go/appeal.jsonl.gz"),
    ]
