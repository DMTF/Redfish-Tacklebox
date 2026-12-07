#! /usr/bin/python
# Copyright Notice:
# Copyright 2019-2026 DMTF. All rights reserved.
# License: BSD 3-Clause License. For full text see link: https://github.com/DMTF/Redfish-Tacklebox/blob/main/LICENSE.md

"""
Sensors Module

File : sensors.py

Brief : This file contains the definitions and functionalities for scanning a
        Redfish service's Power and Thermal properties for sensor readings
"""

from .collections import get_collection_ids, get_collection_member, get_collection_members
from .messages import verify_response

def get_sensors(context, use_id=False):
    """
    Walks a Redfish service for sensor information

    Args:
        context: The Redfish client object with an open session
        use_id: Indicates whether to construct names from 'Id' property values

    Returns:
        A list containing all sensor readings
    """

    sensor_list = []

    # Get the service root to find the chassis collection
    if "Chassis" not in context.root_resp.dict:
        # No chassis collection
        return sensor_list

    # Get the chassis collection and iterate through its collection
    chassis_col = get_collection_members(context, context.root_resp.dict["Chassis"]["@odata.id"])
    for chassis in chassis_col:
        chassis_name = "Chassis " + chassis["Id"]
        if use_id is False and "Name" in chassis:
            chassis_name = chassis["Name"]

        # Get the chassis status
        chassis_instance = {"ChassisName": chassis_name, "Readings": []}
        sensor_list.append(chassis_instance)
        get_discrete_status("State", chassis, chassis_instance["Readings"])

        # If the chassis contains any of the newer power/thermal models, scan based on the common sensor model
        if (
            "EnvironmentMetrics" in chassis
            or "PowerSubsystem" in chassis
            or "ThermalSubsystem" in chassis
            or "Sensors" in chassis
        ):
            # Get readings from the EnvironmentMetrics resource if available
            if "EnvironmentMetrics" in chassis:
                environment = context.get(chassis["EnvironmentMetrics"]["@odata.id"])
                #verify_response(environment)
                for field in environment.dict.keys():
                    get_excerpt_status(chassis_instance["ChassisName"], field, environment.dict, chassis_instance["Readings"])

            # Get readings from the PowerSubsystem resource if available
            if "PowerSubsystem" in chassis:
                power = context.get(chassis["PowerSubsystem"]["@odata.id"])
                verify_response(power)

                # Add information for each power supply reported
                if "PowerSupplies" in power.dict:
                    power_supplies = get_collection_members(context, power.dict["PowerSupplies"]["@odata.id"])
                    for power_supply in power_supplies:
                        power_supply_name = "Power Supply " + power_supply["Id"]
                        if use_id is False and "Name" in power_supply:
                            power_supply_name = power_supply["Name"]
                        get_discrete_status(
                            power_supply_name + " State", power_supply, chassis_instance["Readings"]
                        )
                        if "Metrics" in power_supply:
                            metrics = context.get(power_supply["Metrics"]["@odata.id"])
                            verify_response(metrics)
                            for field in metrics.dict.keys():
                                get_excerpt_status(power_supply_name, field, metrics.dict, chassis_instance["Readings"])

                # Add information for each battery reported
                if "Batteries" in power.dict:
                    batteries = get_collection_members(context, power.dict["Batteries"]["@odata.id"])
                    for battery in batteries:
                        battery_name = "Battery " + battery["Id"]
                        if use_id is False and "Name" in battery:
                            battery_name = battery["Name"]
                        get_discrete_status(battery_name + " State", battery, chassis_instance["Readings"])
                        for field in battery.keys():
                            get_excerpt_status(battery_name, field, battery, chassis_instance["Readings"])
                        if "Metrics" in battery:
                            metrics = context.get(battery["Metrics"]["@odata.id"])
                            verify_response(metrics)
                            for field in metrics.dict.keys():
                                get_excerpt_status(battery_name, field, metrics.dict, chassis_instance["Readings"])

                # Add information for each of the redundancy groups reported
                if "PowerSupplyRedundancy" in power.dict:
                    for i, redundancy in enumerate(power.dict["PowerSupplyRedundancy"]):
                        redundancy_name = "Power Supply Redundancy " + str(i)
                        if use_id is False and "Name" in redundancy:
                            redundancy_name = redundancy["Name"]
                        get_discrete_status(redundancy_name, redundancy, chassis_instance["Readings"])

            # Get readings from the ThermalSubsystem resource if available
            if "ThermalSubsystem" in chassis:
                thermal = context.get(chassis["ThermalSubsystem"]["@odata.id"])
                verify_response(thermal)

                # Add overall thermal metrics
                if "ThermalMetrics" in thermal.dict:
                    metrics = context.get(thermal.dict["ThermalMetrics"]["@odata.id"])
                    #verify_response(metrics)
                    if "TemperatureSummaryCelsius" in metrics.dict:
                        for field in ["Internal", "Intake", "Exhaust", "Ambient"]:
                            get_excerpt_status(chassis_instance["ChassisName"], field, metrics.dict["TemperatureSummaryCelsius"], chassis_instance["Readings"])

                # Add information for each fan reported
                if "Fans" in thermal.dict:
                    fans = get_collection_members(context, thermal.dict["Fans"]["@odata.id"])
                    for fan in fans:
                        fan_name = "Fan " + fan["Id"]
                        if use_id is False and "Name" in fan:
                            fan_name = fan["Name"]
                        get_discrete_status(fan_name + " State", fan, chassis_instance["Readings"])
                        for field in fan.keys():
                            get_excerpt_status(fan_name, field, fan, chassis_instance["Readings"])

                # Add information for each of the redundancy groups reported
                if "FanRedundancy" in thermal.dict:
                    for i, redundancy in enumerate(thermal.dict["FanRedundancy"]):
                        redundancy_name = "Fan Redundancy " + str(i)
                        if use_id is False and "Name" in redundancy:
                            redundancy_name = redundancy["Name"]
                        get_discrete_status(redundancy_name, redundancy, chassis_instance["Readings"])

            # Get all sensor readings if available
            if "Sensors" in chassis:
                sensors = get_collection_members(context, chassis["Sensors"]["@odata.id"])
                for sensor in sensors:
                    get_sensor_status(sensor, chassis_instance["Readings"], use_id=use_id)

        # Older power/thermal models
        else:
            # Get readings from the Power resource if available
            if "Power" in chassis:
                power = context.get(chassis["Power"]["@odata.id"])
                verify_response(power)

                # Add information for each power supply reported
                if "PowerSupplies" in power.dict:
                    for power_supply in power.dict["PowerSupplies"]:
                        power_supply_name = "Power Supply " + power_supply["MemberId"]
                        if use_id is False and "Name" in power_supply:
                            power_supply_name = power_supply["Name"]
                        get_discrete_status(power_supply_name + " State", power_supply, chassis_instance["Readings"])
                        get_analog_status_small(
                            power_supply_name, "ReadingVolts", "V", power_supply, chassis_instance["Readings"]
                        )
                        get_analog_status_small(
                            power_supply_name, "LineInputVoltage", "V", power_supply, chassis_instance["Readings"]
                        )
                        get_analog_status_small(
                            power_supply_name, "PowerCapacityWatts", "W", power_supply, chassis_instance["Readings"]
                        )
                        get_analog_status_small(
                            power_supply_name, "LastPowerOutputWatts", "W", power_supply, chassis_instance["Readings"]
                        )

                # Add information for each of the voltages reported
                if "Voltages" in power.dict:
                    for voltage in power.dict["Voltages"]:
                        voltage_name = "Voltage " + voltage["MemberId"]
                        if use_id is False and "Name" in voltage:
                            voltage_name = voltage["Name"]
                        get_analog_status_full(voltage_name, voltage, chassis_instance["Readings"])

                # Add information for each of the redundancy groups reported
                if "Redundancy" in power.dict:
                    for i, redundancy in enumerate(power.dict["Redundancy"]):
                        redundancy_name = "Power Supply Redundancy " + str(i)
                        if use_id is False and "Name" in redundancy:
                            redundancy_name = redundancy["Name"]
                        get_discrete_status(redundancy_name, redundancy, chassis_instance["Readings"])

            # Get readings from the Thermal resource if available
            if "Thermal" in chassis:
                thermal = context.get(chassis["Thermal"]["@odata.id"])
                verify_response(thermal)

                # Add information for each of the temperatures reported
                if "Temperatures" in thermal.dict:
                    for temperature in thermal.dict["Temperatures"]:
                        temperature_name = "Temperature " + temperature["MemberId"]
                        if use_id is False and "Name" in temperature:
                            temperature_name = temperature["Name"]
                        get_analog_status_full(temperature_name, temperature, chassis_instance["Readings"])

                # Add information for each of the fans reported
                if "Fans" in thermal.dict:
                    for fan in thermal.dict["Fans"]:
                        fan_name = "Fan " + fan["MemberId"]
                        if use_id is False and "Name" in fan:
                            fan_name = fan["Name"]
                        get_analog_status_full(fan_name, fan, chassis_instance["Readings"])

                # Add information for each of the redundancy groups reported
                if "Redundancy" in thermal.dict:
                    for i, redundancy in enumerate(thermal.dict["Redundancy"]):
                        redundancy_name = "Fan Redundancy " + str(i)
                        if use_id is False and "Name" in redundancy:
                            redundancy_name = redundancy["Name"]
                        get_discrete_status(redundancy_name, redundancy, chassis_instance["Readings"])

    return sensor_list


def get_discrete_status(name, object, readings):
    """
    Builds the status reading based on the Status property

    Args:
        name: The name to apply to the reading
        object: The object to parse
        readings: The list of readings to update
    """

    if "Status" not in object:
        # Do not produce a dummy reading if Status is not found
        return
    state, health = get_status(object)

    reading = {
        "Name": name,
        "Reading": state,
        "Units": None,
        "State": state,
        "Health": health,
        "LowerFatal": None,
        "LowerCritical": None,
        "LowerCaution": None,
        "UpperCaution": None,
        "UpperCritical": None,
        "UpperFatal": None,
        "PhysicalContext": None,
    }

    readings.append(reading)


def get_analog_status_full(name, object, readings):
    """
    Builds a full analog reading based on the the contents of an object

    Args:
        name: The name to apply to the reading
        object: The object to parse
        readings: The list of readings to update
    """

    state, health = get_status(object)
    units = None

    if "ReadingCelsius" in object:
        reading_val = object["ReadingCelsius"]
        units = "Cel"
    elif "ReadingVolts" in object:
        reading_val = object["ReadingVolts"]
        units = "V"
    elif "Reading" in object:
        reading_val = object["Reading"]
        if "ReadingUnits" in object:
            if object["ReadingUnits"] == "Percent":
                units = "%"
            else:
                units = object["ReadingUnits"]
    else:
        reading_val = None

    if reading_val is None:
        reading_val = state

    reading = {
        "Name": name,
        "Reading": reading_val,
        "Units": units,
        "State": state,
        "Health": health,
        "LowerFatal": object.get("LowerThresholdFatal", None),
        "LowerCritical": object.get("LowerThresholdCritical", None),
        "LowerCaution": object.get("LowerThresholdNonCritical", None),
        "UpperCaution": object.get("UpperThresholdNonCritical", None),
        "UpperCritical": object.get("UpperThresholdCritical", None),
        "UpperFatal": object.get("UpperThresholdFatal", None),
        "PhysicalContext": object.get("PhysicalContext", None),
    }

    readings.append(reading)


def get_analog_status_small(name, field, units, object, readings):
    """
    Builds an analog reading without thresholds based on a single field

    Args:
        name: The name to apply to the reading
        field: The field with the reading
        units: The units of measure for the reading
        object: The object to parse
        readings: The list of readings to update
    """

    if field not in object:
        return

    reading = {
        "Name": "{} {}".format(name, field),
        "Reading": object[field],
        "Units": units,
        "State": None,
        "Health": None,
        "LowerFatal": None,
        "LowerCritical": None,
        "LowerCaution": None,
        "UpperCaution": None,
        "UpperCritical": None,
        "UpperFatal": None,
        "PhysicalContext": None,
    }

    readings.append(reading)


def get_excerpt_status(name, field, object, readings):
    """
    Builds an analog reading based on an excerpt

    Args:
        name: The name to apply to the reading
        field: The field with the reading
        object: The object to parse
        readings: The list of readings to update
    """

    if field not in object:
        return

    units = None
    if field.endswith("WattHours"):
        units = "W.h"
    elif field.endswith("AmpHours"):
        units = "A.h"
    elif field.endswith("kWh"):
        units = "kW.h"
    elif field.endswith("Watts"):
        units = "W"
    elif field.endswith("Celsius") or field == "Intake" or field == "Ambient" or field == "Exhaust" or field == "Internal":
        units = "Cel"
    elif field.endswith("Percent"):
        units = "%"
    elif field.endswith("Voltage") or field.endswith("Voltages"):
        units = "V"
    elif field.endswith("CurrentAmps"):
        units = "A"
    elif field.endswith("Hz"):
        units = "Hz"
    else:
        return

    if isinstance(object[field], list):
        for i, item in enumerate(object[field]):
            if not isinstance(item, dict):
                return
            if "DataSourceUri" not in item:
                reading = {
                    "Name": "{} {} {}".format(name, field, i),
                    "Reading": item.get("Reading", None),
                    "Units": units,
                    "State": None,
                    "Health": None,
                    "LowerFatal": None,
                    "LowerCritical": None,
                    "LowerCaution": None,
                    "UpperCaution": None,
                    "UpperCritical": None,
                    "UpperFatal": None,
                    "PhysicalContext": None,
                }
                readings.append(reading)
    elif isinstance(object[field], dict):
        if "DataSourceUri" not in object[field]:
            reading = {
                "Name": "{} {}".format(name, field),
                "Reading": object[field].get("Reading", None),
                "Units": units,
                "State": None,
                "Health": None,
                "LowerFatal": None,
                "LowerCritical": None,
                "LowerCaution": None,
                "UpperCaution": None,
                "UpperCritical": None,
                "UpperFatal": None,
                "PhysicalContext": None,
            }
            readings.append(reading)


def get_sensor_status(sensor, readings, use_id=False):
    """
    Builds an analog reading from a sensor

    Args:
        sensor: The sensor
        readings: The list of readings to update
        use_id: Indicates whether to construct names from 'Id' property values
    """

    state, health = get_status(sensor)
    units = sensor.get("ReadingUnits", None)
    reading_val = sensor.get("Reading", None)
    if reading_val is None:
        reading_val = state

    sensor_name = sensor.get("Name", None)
    name = "Sensor " + sensor["Id"]
    if use_id is False and name is not None:
        name = sensor_name

    reading = {
        "Name": name,
        "Reading": reading_val,
        "Units": units,
        "State": state,
        "Health": health,
        "LowerFatal": sensor.get("Thresholds", {}).get("LowerFatal", {}).get("Reading", None),
        "LowerCritical": sensor.get("Thresholds", {}).get("LowerCritical", {}).get("Reading", None),
        "LowerCaution": sensor.get("Thresholds", {}).get("LowerCaution", {}).get("Reading", None),
        "UpperCaution": sensor.get("Thresholds", {}).get("UpperCaution", {}).get("Reading", None),
        "UpperCritical": sensor.get("Thresholds", {}).get("UpperCritical", {}).get("Reading", None),
        "UpperFatal": sensor.get("Thresholds", {}).get("UpperFatal", {}).get("Reading", None),
        "PhysicalContext": sensor.get("PhysicalContext", None),
    }

    readings.append(reading)


def get_status(object):
    """
    Gets the lower status information

    Args:
        object: The object containing the Status property

    Returns:
        The state within Status (None if not found)
        The health within Status (None if not found)
    """

    state = None
    health = None

    if "Status" in object:
        state = object["Status"].get("State", None)
        health = object["Status"].get("Health", None)

    return state, health


def print_sensors(sensor_list):
    """
    Prints the sensor list into a table

    Args:
        sensor_list: The sensor list to print
    """

    sensor_line_format = "  {:25s} | {:12s} | {:8s} | {:8s} | {:8s} | {:8s} | {:8s} | {:8s} | {:8s} | {:32s}"

    # Go through each chassis object in the list
    for chassis in sensor_list:

        print("Chassis '" + chassis["ChassisName"] + "' Status")
        print(
            sensor_line_format.format(
                "Sensor", "Reading", "Health", "LF", "LC", "LNC", "UNC", "UC", "UF", "PhysicalContext"
            )
        )

        # Go through each reading in the chassis
        for reading in chassis["Readings"]:

            # Sanitize the data for printing; use a new object to not modify the original reading data
            reading_pr = {}
            for item in reading:
                if item == "Name":
                    reading_pr["Name"] = reading["Name"][:25]
                elif item == "Reading":
                    if reading["Reading"] is None:
                        reading_pr["Reading"] = "Unknown"
                    elif isinstance(reading["Reading"], int):
                        reading_pr["Reading"] = str(reading["Reading"])
                        if reading["Units"] is not None:
                            reading_pr["Reading"] = reading_pr["Reading"] + " " + reading["Units"]
                    elif isinstance(reading["Reading"], float):
                        reading_pr["Reading"] = "{:.2f}".format(reading["Reading"])
                        if reading["Units"] is not None:
                            reading_pr["Reading"] = reading_pr["Reading"] + " " + reading["Units"]
                    else:
                        reading_pr["Reading"] = str(reading["Reading"])
                elif item == "Units":
                    if reading["Units"] is None:
                        reading_pr["Units"] = ""
                else:
                    if reading[item] is None:
                        reading_pr[item] = "N/A"
                    elif isinstance(reading[item], float):
                        reading_pr[item] = "{:.2f}".format(reading[item])
                    else:
                        reading_pr[item] = str(reading[item])

            # Print it
            print(
                sensor_line_format.format(
                    reading_pr["Name"],
                    reading_pr["Reading"],
                    reading_pr["Health"],
                    reading_pr["LowerFatal"],
                    reading_pr["LowerCritical"],
                    reading_pr["LowerCaution"],
                    reading_pr["UpperCaution"],
                    reading_pr["UpperCritical"],
                    reading_pr["UpperFatal"],
                    reading_pr["PhysicalContext"],
                )
            )
        print("")
