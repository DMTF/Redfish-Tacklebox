#! /usr/bin/python
# Copyright Notice:
# Copyright 2019-2026 DMTF. All rights reserved.
# License: BSD 3-Clause License. For full text see link: https://github.com/DMTF/Redfish-Tacklebox/blob/main/LICENSE.md

"""
Accounts Module

File : accounts.py

Brief : This file contains the definitions and functionalities for managing
        accounts on a Redfish service
"""

from .collections import get_collection_ids, get_collection_member, get_collection_members
from .messages import verify_response
from .tasks import poll_task_monitor
from . import config
from . import exceptions

_accounts_uri_collection = "/redfish/v1/AccountService/Accounts"

def get_users(context):
    """
    Collects user information from a Redfish service

    Args:
        context: The Redfish client object with an open session

    Returns:
        A list containing all users
    """

    user_list = []

    # Go through each account in the account collection
    account_col = get_collection_members(context, _accounts_uri_collection)
    for account in account_col:
        account_info = {
            "UserName": account["UserName"],
            "RoleId": account["RoleId"],
            "Locked": account.get("Locked", False),
            "Enabled": account.get("Enabled", True),
            "PasswordChangeRequired": account.get("PasswordChangeRequired", False),
        }

        # Some implementations always expose "slots" for users; ignore empty slots
        if account_info["UserName"] == "" and account_info["Enabled"] is False:
            continue

        user_list.append(account_info)

    return user_list


def print_users(user_list):
    """
    Prints the user list into a table

    Args:
        user_list: The user list to print
    """

    if len(user_list) == 0:
        print("  No users found")
        print("")
        return

    user_line_format = "  {:20s} | {:20s} | {:10s} | {:10s}"
    print(user_line_format.format("Name", "Role", "Locked", "Enabled"))
    for user in user_list:
        print(user_line_format.format(user["UserName"], user["RoleId"], str(user["Locked"]), str(user["Enabled"])))
    print("")


def add_user(context, user_name, password, role):
    """
    Adds a new user account

    Args:
        context: The Redfish client object with an open session
        user_name: The name of the user to add
        password: The password for the new user
        role: The role for the new user

    Returns:
        The response of the POST
    """

    # Create the new user
    payload = {"UserName": user_name, "Password": password, "RoleId": role}
    response = context.post(_accounts_uri_collection, body=payload)
    if response.status == 405:
        # Some implementations allocate slots for users and don't allow adding in the proper sense
        # Find an empty slot to use
        account_added = False
        account_col = get_collection_members(context, _accounts_uri_collection)
        for account in account_col:
            if account["UserName"] == "" and not account.get("Enabled", True):
                # Empty slot found; PATCH it
                response = context.patch(
                    account["@odata.id"], body=payload, headers={"If-Match": account.get("@odata.etag")} if "@odata.etag" in account else None
                )
                if response.status < 400:
                    # These implementations also might restrict which slots to modify...
                    account_added = True
                    break
    if config.__auto_task_handling__:
        response = poll_task_monitor(context, response, silent=True)
    verify_response(response)
    return response


def delete_user(context, user_name):
    """
    Deletes an existing user account

    Args:
        context: The Redfish client object with an open session
        user_name: The name of the user to delete

    Returns:
        The response of the DELETE
    """

    # Find the user to delete
    user_uri, user_info = _get_user(context, user_name)

    # Delete the user
    response = context.delete(user_uri)
    if response.status == 405:
        # Some implementations keep slots around and don't allow for deleting in the proper sense
        # Some also do not allow for both Enabled and UserName to be modified simultaneously
        modify_user(context, user_name, new_enabled=False)
        return modify_user(context, user_name, new_name="")
    if config.__auto_task_handling__:
        response = poll_task_monitor(context, response, silent=True)
    verify_response(response)
    return response


def modify_user(
    context,
    user_name,
    new_name=None,
    new_password=None,
    new_role=None,
    new_locked=None,
    new_enabled=None,
    new_pass_chng_req=None,
    user_uri=None,
):
    """
    Modifies an existing user account

    Args:
        context: The Redfish client object with an open session
        user_name: The name of the user to modify
        new_name: The new name of the user
        new_password: The new password of the user
        new_role: The new role of the user
        new_locked: The new locked flag of the user
        new_enabled: The new enabled flag of the user
        new_pass_chng_req: The new password change required flag of the user
        user_uri: The URI of the user to modify

    Returns:
        The response of the PATCH
    """

    # Get the current user info
    user_uri, user_info = _get_user(context, user_name, user_uri=user_uri)

    # Build the payload for the new user
    new_info = {}
    if new_name is not None:
        new_info["UserName"] = new_name
    if new_password is not None:
        new_info["Password"] = new_password
    if new_role is not None:
        new_info["RoleId"] = new_role
    if new_locked is not None:
        new_info["Locked"] = new_locked
    if new_enabled is not None:
        new_info["Enabled"] = new_enabled
    if new_pass_chng_req is not None:
        new_info["PasswordChangeRequired"] = new_pass_chng_req

    # Update the user
    response = context.patch(user_uri, body=new_info, headers={"If-Match": user_info.get("@odata.etag")} if "@odata.etag" in user_info else None)
    if config.__auto_task_handling__:
        response = poll_task_monitor(context, response, silent=True)
    verify_response(response)
    return response


def _get_user(context, user_name, user_uri=None):
    """
    Finds a user within the Redfish service

    Args:
        context: The Redfish client object with an open session
        user_name: The name of the user to find
        user_uri: The URI of the user to get

    Returns:
        The URI for the user account
        The contents of the user account resource
    """

    avail_users = []

    if user_uri is not None:
        account = context.get(user_uri)
        verify_response(account)
        if account["UserName"] == user_name:
            return user_uri, account

    account_col = get_collection_members(context, _accounts_uri_collection)
    for account in account_col:
        # Some implementations always expose "slots" for users; ignore empty slots
        if account["UserName"] == "" and not account.get("Enabled", True):
            continue

        avail_users.append(account["UserName"])

        # Check if the name matches
        if account["UserName"] == user_name:
            return account["@odata.id"], account

    # No matches found
    raise exceptions.RedfishCollectionMemberNotFoundError(
        "User '{}' is not found; valid users: {}".format(user_name, ", ".join(avail_users))
    )
