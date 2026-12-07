#! /usr/bin/python
# Copyright Notice:
# Copyright 2019-2026 DMTF. All rights reserved.
# License: BSD 3-Clause License. For full text see link: https://github.com/DMTF/Redfish-Tacklebox/blob/main/LICENSE.md

"""
Licenses Module

File : licenses.py

Brief : This file contains the definitions and functionalities for managing
        licenses on a Redfish service
"""

import base64
import os
from .collections import get_collection_ids, get_collection_member, get_collection_members
from .messages import verify_response
from . import exceptions

_licenses_uri_collection = "/redfish/v1/LicenseService/Licenses"

def get_licenses(context):
    """
    Collects license information from a Redfish service

    Args:
        context: The Redfish client object with an open session

    Returns:
        A list containing all licenses
    """

    return get_collection_members(context, _licenses_uri_collection)


def print_licenses(license_list, details=False):
    """
    Prints the license list into a table

    Args:
        license_list: The license list to print
        details: True to print all the detailed info
    """

    if len(license_list) == 0:
        print("  No licenses found")
        print("")
        return

    license_format = "  {:30s} | {}"
    license_format_detail = "  {:30s} | {}: {}"
    info_properties = [
        {"Format": "{}", "Property": "EntitlementId"},
        {"Format": "Installed on {}", "Property": "InstallDate"},
        {"Format": "Expires on {}", "Property": "ExpirationDate"},
    ]
    detail_list = [
        "Description",
        "LicenseType",
        "LicenseOrigin",
        "Removable",
        "Manufacturer",
        "SKU",
        "PartNumber",
        "SerialNumber",
        "AuthorizationScope",
        "MaxAuthorizedDevices",
        "RemainingUseCount",
    ]

    print(license_format.format("License", "Details"))

    # Go through each license
    for license in license_list:
        info_list = []
        # Build the general info string
        for info in info_properties:
            if info["Property"] in license:
                info_string = info["Format"].format(license[info["Property"]])
            else:
                if info["Property"] == "EntitlementId":
                    # Fallback to ensure there is always something to show
                    info_string = "License " + license["Id"]
            info_list.append(info_string)

        # Print the license info
        print(license_format.format(license["Id"], ", ".join(info_list)))

        # Print details if requested
        if details:
            for detail in detail_list:
                if detail in license:
                    print(license_format_detail.format("", detail, license[detail]))

    print("")


def install_license(context, license_path):
    """
    Installs a new license

    Args:
        context: The Redfish client object with an open session
        license_path: The filepath or URI of the license to install

    Returns:
        The response of the operation
    """

    # Get the license service
    license_service = _get_license_service(context)

    # Determine which installation method to use based on the provided license path
    if os.path.isfile(license_path):
        # Local file; perform via a POST to the license collection
        if "Licenses" not in license_service:
            raise exceptions.RedfishNotImplemented("The license service does not contain a license collection")
        install_uri = license_service["Licenses"]["@odata.id"]

        # Read in the file and convert it to a Base64-encoded string
        with open(license_path, "rb") as file:
            license_file = file.read()
        payload = {"LicenseString": base64.b64encode(license_file).decode("utf-8")}
    else:
        # Remote file; perform via a POST to the Install action
        if "Actions" not in license_service:
            raise exceptions.RedfishNotImplemented("The license service does not contain actions")
        if "#LicenseService.Install" not in license_service["Actions"]:
            raise exceptions.RedfishNotImplemented("The license service does not contain the Install action")
        install_uri = license_service["Actions"]["#LicenseService.Install"]["target"]

        payload = {"LicenseFileURI": license_path}

    # Install the license
    response = context.post(install_uri, body=payload)
    verify_response(response)
    return response


def delete_license(context, license_id):
    """
    Deletes a license

    Args:
        context: The Redfish client object with an open session
        license_id: The identifier of the license to delete

    Returns:
        The response of the operation
    """

    license_instance = get_collection_member(context, _licenses_uri_collection, license_id)
    response = context.delete(license_instance["@odata.id"])
    verify_response(response)
    return response


def _get_license_service(context):
    """
    Collects the license service information from a Redfish service

    Args:
        context: The Redfish client object with an open session

    Returns:
        An object containing information about the license service
    """

    # Get the service root to find the license service
    if "LicenseService" not in context.root_resp.dict:
        # No event service
        raise exceptions.RedfishNotImplemented("Service does not contain a license service")

    # Get the license service
    license_service = context.get(context.root_resp.dict["LicenseService"]["@odata.id"])
    verify_response(license_service)
    return license_service.dict
