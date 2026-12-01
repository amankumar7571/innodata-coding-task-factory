#!/bin/bash
# Harbor oracle: apply the gold patch to the pristine checkout in /app.
set -e
cd /app
git apply /solution/solution.patch
exit 0
