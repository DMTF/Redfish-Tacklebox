#! /usr/bin/python
# Copyright Notice:
# Copyright 2019-2026 DMTF. All rights reserved.
# License: BSD 3-Clause License. For full text see link: https://github.com/DMTF/Redfish-Tacklebox/blob/main/LICENSE.md

"""
Exceptions Module

File : exceptions.py

Brief : This file contains all custom exception definitions for the redfish_utilities module
"""

class RedfishNotImplemented(Exception):
    """
    Raised when the requested function/feature is not implemented by the service
    """

    pass


class RedfishInvalidResponseData(Exception):
    """
    Raised when the response data is invalid/unexpected
    """

    pass


class RedfishCollectionMemberNotFoundError(Exception):
    """
    Raised when the specified member is not found (HTTP Status = 404)
    """

    pass
