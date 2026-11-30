import json5
# Uses json when updating files that don't need comment - includes "" around keys
import json
from flask import current_app
import logging
from typing import Literal
from vlcbserver.config import Config
from vlcbserver.extensions import vlcb
from vlcbserver.railway.device.vlcbnode import VLCBNode
from vlcbserver.railway.device.vlcbev import VLCBEv

logger = logging.getLogger(__name__)


####################################################
# Shares data between mainThread (USB handlder)
# and flaskThread (web app)
# mainThread can read/write, flaskThread = mostly read-only
####################################################



class DeviceManager ():
    def __init__ (self):
        # objects are internal. They must not be accessed directly by flask
        # Uses dict (in gui a list was used)
        # dict ensures don't end up with duplicates and makes finding easier
        # when dealing with simultaneous updates
        self._devices = {}

        # Snapshot (shallow copy) of the dict for safe threads
        self._snapshot = {}


    ####################################################
    # Mainthread only - updates data
    ####################################################


    def load_devices(self, data_dirs):
        # Future load definiations / translations etc.
        # devices is populated from actual data from the vlcb
        pass

    def add_device(self, device_id, mode, can_id, data):
        """ Extracts from the data (vlcb formatted)"""
        #print (f"Device added {device_id}, {mode}, {can_id}, {data}")
        if device_id in self._devices:
            logger.info("Duplicate device found")
        else:
            self._devices[device_id] = VLCBNode (device_id, mode, can_id, data['ManufId'], data['ModId'], data['Flags'])

        # Update the snapshot
        self._snapshot = self._devices.copy()

    def remove_device(self, device_id):
        if device_id in self._devices:
            del self._devices[device_id]
            self._snapshot = self._devices.copy()


    
    ####################################################
    # Public - read / thread safe updates vi mesg queue
    ####################################################


    def get_list_devices (self):
        #print (f"Device list: {self._snapshot.to_dict()}")
        # Returns a list with dict from each device
        return [item.to_dict() for item in self._snapshot.values()]

    def get_list_device_names(self):
        print (f"Device list: {self._snapshot.values()}")
        return list(self._snapshot.values())

    def get_all_device_objects_dict(self):
        return self._snapshot.copy()

    def get_device_by_id (self, device_id):
        return self._devices.get(device_id)

    def get_devices_status_web (self):
        return []

# Singleton for the DeviceManager
device_manager = DeviceManager()