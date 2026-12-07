#! /usr/bin/python
# Copyright Notice:
# Copyright 2019-2026 DMTF. All rights reserved.
# License: BSD 3-Clause License. For full text see link: https://github.com/DMTF/Redfish-Tacklebox/blob/main/LICENSE.md

"""
Logs Module

File : logs.py

Brief : This file contains the definitions and functionalities for interacting
        with the log service for a given Redfish service
"""

from .collections import get_collection_ids, get_collection_member, get_collection_members
from .messages import verify_response
from . import exceptions
from enum import Enum


class log_container(Enum):
    """
    Types of resources that contain log services
    """

    MANAGER = "Managers"
    CHASSIS = "Chassis"
    SYSTEM = "Systems"


class diagnostic_data_types(Enum):
    """
    Types of diagnostic data that can be requested
    """

    MANAGER = "Manager"
    PRE_OS = "PreOS"
    OS = "OS"
    OEM = "OEM"

    def __str__(self):
        return self.value

_container_collection_uri_pattern = "/redfish/v1/{}"
_log_service_uri_pattern = "/redfish/v1/{}/{}/LogServices/{}"
_log_service_collection_uri_pattern = "/redfish/v1/{}/{}/LogServices"

def get_log_service_ids(context, container_type=log_container.MANAGER, container_id=None):
    """
    Finds the log service collection and returns all of the member's identifiers

    Args:
        context: The Redfish client object with an open session
        container_type: The type of resource containing the log service (manager, system, or chassis)
        container_id: The container instance to locate; if None, perform on the only container

    Returns:
        The container identifier that was located
        A list of identifiers of the members of the log service collection
    """

    # Get the container
    container = get_collection_member(context, _container_collection_uri_pattern.format(container_type.value), container_id)

    # Check if the container has log services
    if "LogServices" not in container:
        raise exceptions.RedfishNotImplemented("'{}' does not contain a log service collection".format(container["Id"]))

    # Get the log service collection and iterate through its collection
    return container["Id"], get_collection_ids(context, container["LogServices"]["@odata.id"])


def get_log_service(context, container_type=log_container.MANAGER, container_id=None, log_service_id=None):
    """
    Finds a log service matching the given ID and returns its resource

    Args:
        context: The Redfish client object with an open session
        container_type: The type of resource containing the log service (manager, system, or chassis)
        container_id: The container instance to locate; if None, perform on the only container
        log_service_id: The log service to locate; if None, perform on the only log service

    Returns:
        The log service resource
    """

    # If given an identifier, get the log service directly
    if container_id is not None and log_service_id is not None:
        log_service = context.get(_log_service_uri_pattern.format(container_type.value, container_id, log_service_id))
        if log_service.status == 404:
            container_id, avail_logs = get_log_service_ids(context, container_type, container_id)
            raise exceptions.RedfishNotImplemented(
                "'{}' does not contain a log service called '{}'; valid log services: {}".format(
                    container_id, log_service_id, ", ".join(avail_logs)
                )
            )
        verify_response(log_service)
        log_service = log_service.dict
    # One or both identifiers not given; see if there's exactly one member
    else:
        container_id, avail_logs = get_log_service_ids(context, container_type, container_id)
        log_service = get_collection_member(context, _log_service_collection_uri_pattern.format(container_type.value, container_id), log_service_id)

    return log_service


def get_log_entries(
    context,
    container_type=log_container.MANAGER,
    container_id=None,
    log_service_id=None,
    log_service=None,
    first=None,
    max_entries=None,
    start_time=None,
    end_time=None,
):
    """
    Finds the log entries of a log service matching the given ID

    Args:
        context: The Redfish client object with an open session
        container_type: The type of resource containing the log service (manager, system, or chassis)
        container_id: The container instance with the log service; if None, perform on the only container
        log_service_id: The log service with the logs; if None, perform on the only log service
        log_service: Existing log service resource from which to get log entries
        first: The index of the first log entry to collect
        max_entries: The maximum number of entries to collect
        start_time: The timestamp of the oldest log entry to collect in ISO8601 date-time format
        end_time: The timestamp of the latest log entry to collect in ISO8601 date-time format

    Returns:
        An array of log entries
    """

    if log_service is None:
        log_service = get_log_service(context, container_type, container_id, log_service_id)
    if "Entries" not in log_service:
        raise exceptions.RedfishNotImplemented("Log service '{}' does not provide entries".format(log_service["Id"]))

    # Read in the log entries
    log_entries = []
    query = {}
    if first is not None:
        query["$skip"] = str(first)
    if start_time is not None and end_time is not None:
        query["$filter"] = "Created ge '{}' and Created le '{}'".format(start_time, end_time)
    elif start_time is not None:
        query["$filter"] = "Created ge '{}'".format(start_time)
    elif end_time is not None:
        query["$filter"] = "Created le '{}'".format(end_time)
    if not query:
        query = None
    log_entry_col = context.get(log_service["Entries"]["@odata.id"], args=query)
    verify_response(log_entry_col)
    log_entries.extend(log_entry_col.dict["Members"])

    # If a next link is provided, iterate over it and add to the log entry list
    while "Members@odata.nextLink" in log_entry_col.dict:
        if max_entries is not None and len(log_entries) >= max_entries:
            break
        log_entry_col = context.get(log_entry_col.dict["Members@odata.nextLink"])
        verify_response(log_entry_col)
        log_entries.extend(log_entry_col.dict["Members"])

    if max_entries is not None:
        del log_entries[max_entries:]

    return log_entries


def print_log_entries(log_entries, details=False):
    """
    Prints a set of log entries in a table

    Args:
        log_entries: The log entries to print
        details: Flag indicating if details should be displayed
    """

    # Set up templates
    entry_line_format = "  {:5s} | {:25s} | {}"
    detail_line_format = "  {:33s} | {}: {}"
    detail_list = [
        "Severity",
        "EntryType",
        "OemRecordFormat",
        "EntryCode",
        "OemLogEntryCode",
        "SensorType",
        "OemSensorType",
        "GeneratorId",
        "SensorNumber",
        "EventType",
        "EventId",
        "EventGroupId",
        "MessageId",
        "MessageArgs",
    ]
    print(entry_line_format.format("Id", "Timestamp", "Message"))

    # Go through each entry and print the info
    for entry in log_entries:
        timestamp_property = "Created"
        if "EventTimestamp" in entry:
            timestamp_property = "EventTimestamp"
        print(
            entry_line_format.format(
                entry["Id"],
                entry.get(timestamp_property, "Unknown"),
                entry.get("Message", entry["MessageId"]).replace("\n", "; "),
            )
        )
        if details:
            for detail in detail_list:
                if detail in entry:
                    print(detail_line_format.format("", detail, entry[detail]))


def clear_log_entries(
    context, container_type=log_container.MANAGER, container_id=None, log_service_id=None, log_service=None
):
    """
    Clears the log entries of a log service matching the given ID

    Args:
        context: The Redfish client object with an open session
        container_type: The type of resource containing the log service (manager, system, or chassis)
        container_id: The container instance with the log service; if None, perform on the only container
        log_service_id: The log service with the logs; if None, perform on the only log service
        log_service: Existing log service resource to clear

    Returns:
        The response of the action
    """

    if log_service is None:
        log_service = get_log_service(context, container_type, container_id, log_service_id)

    # Find the ClearLog action
    if "Actions" not in log_service:
        raise exceptions.RedfishNotImplemented(
            "Log service '{}' does not support log clearing".format(log_service["Id"])
        )
    if "#LogService.ClearLog" not in log_service["Actions"]:
        raise exceptions.RedfishNotImplemented(
            "Log service '{}' does not support log clearing".format(log_service["Id"])
        )
    clear_uri = log_service["Actions"]["#LogService.ClearLog"]["target"]

    # Clear the log
    response = context.post(clear_uri, body={})
    verify_response(response)
    return response


def collect_diagnostic_data(
    context,
    container_type=log_container.MANAGER,
    container_id=None,
    log_service_id=None,
    diagnostic_data_type=None,
    oem_data_type=None,
    log_service=None,
):
    """
    Performs diagnostic data collection of a log service matching the given ID

    Args:
        context: The Redfish client object with an open session
        container_type: The type of resource containing the log service (manager, system, or chassis)
        container_id: The container instance with the log service; if None, perform on the only container
        log_service_id: The log service with the logs; if None, perform on the only log service
        diagnostic_data_type: The type of diagnostic data to collect (manager, pre OS, OS, OEM)
        oem_data_type: The type of OEM data to collect
        log_service: Existing log service resource from which to collect diagnostic data

    Returns:
        The response of the action
    """

    if log_service is None:
        log_service = get_log_service(context, container_type, container_id, log_service_id)

    # Find the ClearLog action
    if "Actions" not in log_service:
        raise exceptions.RedfishNotImplemented(
            "Log service '{}' does not support collecting diagnostic data".format(log_service["Id"])
        )
    if "#LogService.CollectDiagnosticData" not in log_service["Actions"]:
        raise exceptions.RedfishNotImplemented(
            "Log service '{}' does not support collecting diagnostic data".format(log_service["Id"])
        )
    collect_uri = log_service["Actions"]["#LogService.CollectDiagnosticData"]["target"]

    # Collect diagnostic data
    if diagnostic_data_type is None:
        diagnostic_data_type = diagnostic_data_types.MANAGER
    payload = {"DiagnosticDataType": diagnostic_data_type.value}
    if oem_data_type is not None and diagnostic_data_type == diagnostic_data_types.OEM:
        # Only include OEMDiagnosticDataType if the OEM type is requested
        payload["OEMDiagnosticDataType"] = oem_data_type
    response = context.post(collect_uri, body=payload)
    verify_response(response)
    return response


def download_diagnostic_data(context, collect_response):
    """
    Downloads the diagnostic data based on the response from the collect action

    Args:
        context: The Redfish client object with an open session
        collect_response: The response object from the collect diagnostic data action

    Returns:
        The name of the file downloaded from the service
        An array of bytes containing the file contents
    """

    # Follow the Location header to the log entry
    entry_uri = collect_response.getheader("Location")
    if entry_uri is None:
        raise exceptions.RedfishInvalidResponseData(
            "The response to collecting diagnostic data does not contain a location for the data"
        )

    # Get the log entry
    response = context.get(entry_uri)
    verify_response(response)
    if "AdditionalDataURI" not in response.dict:
        raise exceptions.RedfishNotImplemented(
            "The log entry for the collected data does not contain an additional data link"
        )

    # Download the file
    filename = response.dict["AdditionalDataURI"].split("/")[-1]
    response = context.get(response.dict["AdditionalDataURI"])
    verify_response(response)
    return (
        filename,
        response._http_response.content,
    )  # TODO: May need to push support in python-redfish-library to have a proper method of getting raw content
