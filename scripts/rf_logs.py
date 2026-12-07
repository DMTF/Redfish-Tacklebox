#! /usr/bin/python
# Copyright Notice:
# Copyright 2019-2026 DMTF. All rights reserved.
# License: BSD 3-Clause License. For full text see link: https://github.com/DMTF/Redfish-Tacklebox/blob/main/LICENSE.md

"""
Redfish Logs

File : rf_logs.py

Brief : This script uses the redfish_utilities module to manage logs
"""

import argparse
import datetime
import logging
import sys
import traceback

import redfish
from redfish.messages import RedfishPasswordChangeRequiredError

import redfish_utilities

# Get the input arguments
argget = argparse.ArgumentParser(description="A tool to manage logs on a Redfish service")
argget.add_argument("--user", "-u", type=str, required=True, help="The user name for authentication")
argget.add_argument("--password", "-p", type=str, required=True, help="The password for authentication")
argget.add_argument("--rhost", "-r", type=str, required=True, help="The address of the Redfish service (with scheme)")
argget.add_argument(
    "--manager", "-m", type=str, nargs="?", default=False, help="The ID of the manager containing the log service"
)
argget.add_argument(
    "--system", "-s", type=str, nargs="?", default=False, help="The ID of the system containing the log service"
)
argget.add_argument(
    "--chassis", "-c", type=str, nargs="?", default=False, help="The ID of the chassis containing the log service"
)
argget.add_argument("--log", "-l", type=str, help="The ID of the resource containing the log service")
argget.add_argument("--first", "-first", type=int, help="The index of the first log entry to collect")
argget.add_argument("--max", "-max", type=int, help="The maximum number of log entries to collect")
argget.add_argument(
    "--starttime",
    "-start",
    type=str,
    help="The timestamp of the oldest log entry to collect in ISO8601 date-time format",
)
argget.add_argument(
    "--endtime", "-end", type=str, help="The timestamp of the newest log entry to collect in ISO8601 date-time format"
)
argget.add_argument(
    "--details", "-details", action="store_true", help="Indicates details to be shown for each log entry"
)
argget.add_argument("--clear", "-clear", action="store_true", help="Indicates if the log should be cleared")
argget.add_argument("--debug", action="store_true", help="Creates debug file showing HTTP traces and exceptions")
args = argget.parse_args()

# Determine the target log service based on the inputs
# Effectively if the user gives multiple targets, some will be ignored
container_type = redfish_utilities.log_container.MANAGER
container_id = None
if args.manager is not False:
    container_type = redfish_utilities.log_container.MANAGER
    container_id = args.manager
elif args.system is not False:
    container_type = redfish_utilities.log_container.SYSTEM
    container_id = args.system
elif args.chassis is not False:
    container_type = redfish_utilities.log_container.CHASSIS
    container_id = args.chassis

if args.debug:
    log_file = "rf_logs-{}.log".format(datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S"))
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    logger = redfish.redfish_logger(log_file, log_format, logging.DEBUG)
    logger.info("rf_logs Trace")

# Set up the Redfish object
redfish_obj = None
try:
    redfish_obj = redfish.redfish_client(
        base_url=args.rhost, username=args.user, password=args.password, timeout=30, max_retry=3
    )
    redfish_obj.login(auth="session")
except RedfishPasswordChangeRequiredError:
    redfish_utilities.print_password_change_required_and_logout(redfish_obj, args)
    sys.exit(1)
except Exception:
    raise

exit_code = 0
try:
    # Either clear the logs or get/print the logs
    if args.clear:
        # Clear log was requested
        print("Clearing the log...")
        response = redfish_utilities.clear_log_entries(redfish_obj, container_type, container_id, args.log)
        response = redfish_utilities.poll_task_monitor(redfish_obj, response)
        redfish_utilities.verify_response(response)
    else:
        # Print log was requested
        log_entries = redfish_utilities.get_log_entries(
            redfish_obj,
            container_type=container_type,
            container_id=container_id,
            log_service_id=args.log,
            first=args.first,
            max_entries=args.max,
            start_time=args.starttime,
            end_time=args.endtime,
        )
        try:
            from signal import SIG_DFL, SIGPIPE, signal

            signal(SIGPIPE, SIG_DFL)
        except Exception:   # noqa: BLE001, S110
            # Windows does not support SIGPIPE; no need to modify the handling
            pass
        redfish_utilities.print_log_entries(log_entries, args.details)
except Exception as e:  # noqa: BLE001
    if args.debug:
        logger.error(f"Caught exception:\n\n{traceback.format_exc()}\n")
    exit_code = 1
    print(e)
finally:
    # Log out
    redfish_utilities.logout(redfish_obj)
sys.exit(exit_code)
