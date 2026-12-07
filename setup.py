# Copyright Notice:
# Copyright 2019-2026 DMTF. All rights reserved.
# License: BSD 3-Clause License. For full text see link: https://github.com/DMTF/Redfish-Tacklebox/blob/main/LICENSE.md

import os
from codecs import open

from setuptools import Command as _Command
from setuptools import setup


class Pyinstaller(_Command):
    description: "Pyinstaller"

    def __init__(self, dist, **kw):
        super().__init__(dist, **kw)
        self.flags = ""
        self.scripts = []
        self.packages = []
        self.user_options = []
        if not os.path.exists("./dist"):
            os.mkdir("dist")
        if not os.path.exists("./spec"):
            os.mkdir("spec")

    def initialize_options(self):
        self.flags = ""
        self.scripts = []
        self.packages = []

    def finalize_options(self):
        self.flags = "--specpath ./spec"
        self.scripts = self.distribution.scripts
        self.packages = self.distribution.packages
        for package in self.packages:
            self.flags = f"{self.flags} --collect-all {package}"

    def pyinstaller(self, target):
        if os.system(f"pyinstaller --onefile {target} {self.flags}"):
            raise OSError("PyInstaller failed!")

    def run(self):
        for scripts in self.scripts:
            self.pyinstaller(scripts)


with open("README.md", "r", "utf-8") as f:
    long_description = f.read()

setup(
    name="redfish_utilities",
    version="3.5.2",
    description="Redfish Utilities",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="DMTF, https://www.dmtf.org/standards/feedback",
    license='BSD 3-clause "New" or "Revised License"',
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "License :: OSI Approved :: BSD License",
        "Programming Language :: Python :: 3",
        "Topic :: Communications",
    ],
    keywords="Redfish",
    url="https://github.com/DMTF/Redfish-Tacklebox",
    packages=["redfish_utilities", "redfish_utilities_scripts"],
    entry_points={
        "console_scripts": [
            "rf_accounts.py=redfish_utilities_scripts.rf_accounts.py:__main__",
            "rf_assembly.py=redfish_utilities_scripts.rf_assembly.py:__main__",
            "rf_bios_settings.py=redfish_utilities_scripts.rf_bios_settings.py:__main__",
            "rf_boot_override.py=redfish_utilities_scripts.rf_boot_override.py:__main__",
            "rf_certificates.py=redfish_utilities_scripts.rf_certificates.py:__main__",
            "rf_component_integrity.py=redfish_utilities_scripts.rf_component_integrity.py:__main__",
            "rf_diagnostic_data.py=redfish_utilities_scripts.rf_diagnostic_data.py:__main__",
            "rf_discover.py=redfish_utilities_scripts.rf_discover.py:__main__",
            "rf_event_service.py=redfish_utilities_scripts.rf_event_service.py:__main__",
            "rf_firmware_inventory.py=redfish_utilities_scripts.rf_firmware_inventory.py:__main__",
            "rf_licenses.py=redfish_utilities_scripts.rf_licenses.py:__main__",
            "rf_logs.py=redfish_utilities_scripts.rf_logs.py:__main__",
            "rf_manager_config.py=redfish_utilities_scripts.rf_manager_config.py:__main__",
            "rf_power_equipment.py=redfish_utilities_scripts.rf_power_equipment.py:__main__",
            "rf_power_reset.py=redfish_utilities_scripts.rf_power_reset.py:__main__",
            "rf_raw_request.py=redfish_utilities_scripts.rf_raw_request.py:__main__",
            "rf_sel.py=redfish_utilities_scripts.rf_sel.py:__main__",
            "rf_sensor_list.py=redfish_utilities_scripts.rf_sensor_list.py:__main__",
            "rf_sys_inventory.py=redfish_utilities_scripts.rf_sys_inventory.py:__main__",
            "rf_test_event_listener.py=redfish_utilities_scripts.rf_test_event_listener.py:__main__",
            "rf_thermal_equipment.py=redfish_utilities_scripts.rf_thermal_equipment.py:__main__",
            "rf_update.py=redfish_utilities_scripts.rf_update.py:__main__",
            "rf_virtual_media.py=redfish_utilities_scripts.rf_virtual_media.py:__main__",
        ]
    },
    install_requires=["redfish>=3.2.1", "XlsxWriter>=1.2.7", "requests", "cryptography", "pyOpenSSL"],
    cmdclass={"pyinstaller": Pyinstaller},
)
