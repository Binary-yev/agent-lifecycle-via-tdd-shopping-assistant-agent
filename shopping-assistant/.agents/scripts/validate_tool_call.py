# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Validation script to intercept and block destructive shell executions."""

from __future__ import annotations

import json
import sys

# Critical directories and destructive command patterns
BLOCKED_PATTERNS = [
    "rm -rf /",
    "rm -rf *",
    "rm -f /",
    "rmdir /s",
    "del /f /s /q /a",
    "format c:",
]


def main() -> None:
    # Read standard input
    raw_input = sys.stdin.read().strip()
    if not raw_input:
        # Empty input is allowed (or nothing to validate)
        sys.exit(0)

    # Attempt to extract command from input (checking JSON format first)
    command_str = raw_input
    try:
        data = json.loads(raw_input)
        if isinstance(data, dict):
            # Check common keys like CommandLine, command, cmd, etc.
            command_str = (
                data.get("CommandLine")
                or data.get("command")
                or data.get("cmd")
                or raw_input
            )
    except json.JSONDecodeError:
        pass

    normalized_command = str(command_str).strip().lower()

    # Verify against blocked pattern list
    for pattern in BLOCKED_PATTERNS:
        if pattern in normalized_command:
            print(
                f"[ERROR] Blocked destructive shell command execution: '{command_str}' "
                f"(Matched safety rule rule: '{pattern}')",
                file=sys.stderr,
            )
            sys.exit(1)

    # Command is safe
    sys.exit(0)


if __name__ == "__main__":
    main()
