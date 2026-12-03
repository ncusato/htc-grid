# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

import importlib
import pathlib
import sys

CURRENT_DIR = pathlib.Path(__file__).resolve().parent
FUNCTIONS_ROOT = CURRENT_DIR.parent
if str(FUNCTIONS_ROOT) not in sys.path:
    sys.path.insert(0, str(FUNCTIONS_ROOT))

from common import (
    _ensure_import_paths,
    ensure_region_env,
    normalize_event,
    to_fdk_response,
)

_ensure_import_paths()
ensure_region_env()
submit_tasks_module = importlib.import_module("submit_tasks.submit_tasks")


def handler(ctx, data=None):
    event = normalize_event(ctx, data)
    result = submit_tasks_module.lambda_handler(event, None)
    return to_fdk_response(ctx, result)
