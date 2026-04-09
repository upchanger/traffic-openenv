# server/__init__.py
# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.
#
# This source code is licensed under the BSD-style license found in the
# LICENSE file in the root directory of this source tree.

"""Traffic Signal environment server components."""

# FIX: This file is intentionally kept import-free (no eager imports).
#
# ROOT CAUSE OF SUBMISSION FAILURE:
# The OpenEnv validator imports grader functions via their module path,
# e.g. `from server.graders import easy_grader`.
#
# When Python imports ANY symbol from the `server` package, it ALWAYS
# executes server/__init__.py first. The previous version of this file
# eagerly imported TrafficSignalEnvironment:
#
#   from .traffic_signal_environment import TrafficSignalEnvironment
#
# That triggered the full import chain:
#   server/__init__.py
#     → traffic_signal_environment.py
#       → from openenv.core.env_server.interfaces import Environment  ← FAILS
#       → from dotenv import load_dotenv                               ← FAILS
#
# If the validator's Python environment doesn't have openenv-core or
# python-dotenv installed, the import raises ImportError — which means
# server.graders is considered un-importable, all 3 graders fail,
# and the validator reports "Not enough tasks with graders".
#
# graders.py itself has ZERO imports (pure Python functions), so it is
# always safe to import. Keeping __init__.py empty ensures that
# `from server.graders import easy_grader` works in ANY environment.