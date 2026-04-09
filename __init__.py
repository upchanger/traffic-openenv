# __init__.py (root package)
# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree.

"""Traffic Signal Environment."""

# FIX: Use lazy imports so that importing this package does NOT immediately
# trigger openenv.core or other heavy dependencies.
# The validator may import sub-modules (like server.graders) which causes
# Python to walk up and execute parent __init__.py files too.
# Any eager import here that fails will break grader validation.

def __getattr__(name):
    if name == "TrafficSignalEnv":
        from .client import TrafficSignalEnv
        return TrafficSignalEnv
    if name == "TrafficSignalAction":
        from .models import TrafficSignalAction
        return TrafficSignalAction
    if name == "TrafficObservation":
        from .models import TrafficObservation
        return TrafficObservation
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "TrafficSignalAction",
    "TrafficObservation",
    "TrafficSignalEnv",
]