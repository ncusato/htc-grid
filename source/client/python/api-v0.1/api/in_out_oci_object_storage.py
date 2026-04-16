# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

from api.in_out_s3 import InOutS3


class InOutOCIObjectStorage(InOutS3):
    """OCI Object Storage backend scaffold.

    OCI Object Storage supports an S3-compatible API, so we reuse the existing
    S3 implementation by injecting a custom resource client.
    """

    def __init__(
        self,
        namespace,
        region,
        subnamespace=None,
        object_storage_custom_resource=None,
    ):
        super().__init__(
            namespace=namespace,
            region=region,
            s3_kms_key_id=None,
            subnamespace=subnamespace,
            s3_custom_resource=object_storage_custom_resource,
        )
