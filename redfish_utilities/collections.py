#! /usr/bin/python
# Copyright Notice:
# Copyright 2019-2026 DMTF. All rights reserved.
# License: BSD 3-Clause License. For full text see link: https://github.com/DMTF/Redfish-Tacklebox/blob/main/LICENSE.md

"""
Collections Module

File : collections.py

Brief : This file contains the definitions and functionalities for performing
        operations with resource collections
"""

from .messages import verify_response
from . import config
from . import exceptions


def get_collection_ids(context, collection_uri):
    """
    Iterates over a collection and returns the identifiers of all members

    Args:
        context: The Redfish client object with an open session
        collection_uri: The URI of the collection to process

    Returns:
        A list of identifiers of the members of the collection
    """

    # Get the collection and iterate through its collection
    avail_members = []
    collection = context.get(collection_uri)
    if collection.status == 404:
        raise exceptions.RedfishNotImplemented("Service does not contain a collection at URI {}".format(collection_uri))
    verify_response(collection)
    while True:
        for member in collection.dict["Members"]:
            avail_members.append(member["@odata.id"].strip("/").split("/")[-1])
        if "Members@odata.nextLink" not in collection.dict:
            break
        collection = context.get(collection.dict["Members@odata.nextLink"])
        verify_response(collection)

    return avail_members


def get_collection_member(context, collection_uri, member_id):
    """
    Gets a specific member from a collection

    Args:
        context: The Redfish client object with an open session
        collection_uri: The URI of the collection to process
        member_id: The identifier of the member to get

    Returns:
        The member with the specified identifier
    """

    # If given an identifier, get the member directly
    if member_id is not None:
        member = context.get(collection_uri + "/" + member_id)
    # No identifier given; see if there's exactly one member
    else:
        avail_members = get_collection_ids(context, collection_uri)
        if len(avail_members) == 1:
            member = context.get(collection_uri + "/" + avail_members[0])
        else:
            raise exceptions.RedfishCollectionMemberNotFoundError(
                "Collection at URI {} does not contain exactly one member; a target member needs to be specified: {}".format(
                    collection_uri, ", ".join(avail_members)
                )
            )

    if member.status == 404:
        avail_ids = get_collection_ids(context, collection_uri)
        raise exceptions.RedfishCollectionMemberNotFoundError(
            "Collection at URI {} does not contain member '{}'; valid members: {}".format(
                collection_uri, member_id, ", ".join(avail_ids)
            )
        )
    verify_response(member)
    return member.dict

def get_collection_members(context, collection_uri):
    """
    Iterates over a collection and returns all members

    Args:
        context: The Redfish client object with an open session
        collection_uri: The URI of the collection to process

    Returns:
        A list of the members of the collection
    """

    try:
        use_expand = context.root_resp.dict["ProtocolFeaturesSupported"]["ExpandQuery"]["NoLinks"]
    except Exception:
        use_expand = False
    if config.__skip_expand__:
        use_expand = False

    members = []
    collection = context.get(collection_uri, args={"$expand": "."} if use_expand else None)
    if collection.status == 404:
        raise exceptions.RedfishNotImplemented("Service does not contain a collection at URI {}".format(collection_uri))
    verify_response(collection)
    while True:
        for member in collection.dict["Members"]:
            if use_expand and "Id" in member:
                members.append(member)
            else:
                # Member not expanded (or expand was not attempted); get the member directly
                member_response = context.get(member["@odata.id"])
                verify_response(member_response)
                members.append(member_response.dict)
        if "Members@odata.nextLink" not in collection.dict:
            break
        collection = context.get(collection.dict["Members@odata.nextLink"])
        verify_response(collection)

    return members
