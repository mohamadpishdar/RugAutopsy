"""Internet Archive counts for the honest-failure projects, in one command (Windows, macOS, Linux).

    python scripts/hpc/collect_honest_failure_archive.py

Reads data/honest_failures_wayback_targets.csv, writes data/honest_failures_wayback_counts.csv,
then merges everything into data/honest_failures.csv. Needs only Python 3 and internet access.
About 80 requests at one per second: a few minutes. Safe to stop and start again.

Only the counts up to the first transfer (wb_site_start_oc, wb_x_start_oc) are used. The targets
file fills start/mid with the first transfer and 30 days later, since the end of these projects
is not needed by the feature sets they are scored with.
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "..", "data")
os.environ["WAYBACK_TARGETS"] = os.path.join(DATA, "honest_failures_wayback_targets.csv")
os.environ["WAYBACK_OUT"] = os.path.join(DATA, "honest_failures_wayback_counts.csv")
sys.argv = sys.argv[:1]
runpy.run_path(os.path.join(HERE, "..", "wayback_collect.py"), run_name="__main__")
runpy.run_path(os.path.join(HERE, "build_honest_failures.py"), run_name="__main__")
