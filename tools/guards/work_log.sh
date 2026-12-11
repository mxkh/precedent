#!/bin/sh
cd "$(dirname "$0")/../.." && exec python3 -B -m tools.guards.work_log
