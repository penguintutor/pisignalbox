# Device Manager for Server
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
from vlcbserver.railway.device.deviceutils import discover, discover_evn, discover_nevn, discover_nerd

logger = logging.getLogger(__name__)


####################################################
# Shares data between mainThread (USB handlder)
# and flaskThread (web app)
# mainThread can read/write, flaskThread = mostly read-only
####################################################



class TrackViewManager ():
    def __init__ (self):
        # objects are internal. They must not be accessed directly by flask
        # Uses dict (in gui a list was used)
        # dict ensures don't end up with duplicates and makes finding easier
        # when dealing with simultaneous updates
        self._layout = None

        # Snapshot (shallow copy) of the dict for safe threads
        self._snapshot = {}


    ####################################################
    # Mainthread only - updates data
    ####################################################


    def register_layout(self, layout_instance):
        self.active_layout = layout_instance

    def get_all_nodes(self):
        return self.active_layout.track_view_nodes

    def get_nodes_list_names(self):
        node_list = []
        for node in self.active_layout.track_view_nodes:
            node_list.append(node.name)
        return node_list

    def get_nodes_list_dict(self):
        """ Returns nodes as a list of dict of elements needed for web display"""
        nodes = []
        for node in self.active_layout.track_view_nodes:
            nodes.append(node.to_dict())
        return nodes


    def name_to_key (self, name):
        return self.active_layout.node_name_to_key(name)

    def key_to_name (self, key):
        if key in self.nodes.keys():
            return self.nodes[key].name
        # if no name found then name equals key
        return key
    
    def get_node_from_name (self, name):
        return self.active_layout.get_node_from_name(name)


    def set_name (self, node_id, name):
        if node_id not in self.nodes.keys():
            return False
        # This must be through method and not directly editing name
        # so as to be updated in the QStandardItem
        self.nodes[node_id].set_name(name)
        return True


    def update_node (self, node_id, upd_dict):
        return self.nodes[node_id].update_node(upd_dict)
    
    # updates event, field is the field to update (eg. "name")
    def update_ev (self, node_id, ev_id, field, value):
        if node_id not in self.nodes.keys():
            return False
        return self.nodes[node_id].update_ev(ev_id, field, value)
        
    
    def get_gui_node (self, node_id):
        return self.other_nodes["Gui"][node_id]

    
    
    def add_variable (self, variable_name):
        self.other_nodes['Variable'].append(variable_name)

    def get_variable_names (self):
        return self.other_nodes['Variable']

    
    ####################################################
    # Public - read / thread safe updates vi mesg queue
    ####################################################


    # Return Gui object matching name
    # Or return None
    def get_track_view_node_from_name (self, name):
        return self.active_layout.get_node_from_name(name)
        
                
    # Get list of nodes by names
    # null_events determines whether to check if the nodes must have events
    def get_nodes_names(self, null_events=True):
        node_list = []

        for node in self.active_layout.track_view_nodes:
            # if no children and don't want (eg. when selecting a child)
            # skip
            if null_events == False and node.num_elements() < 1:
                continue
            node_list.append(node.name)

        return node_list

    # Based on node_id and evnaame get event_id
    def evname_to_evid (self, node_id, evname):
        node = self.nodes[node_id]
        for key in node.ev.keys():
            # Allow either event name, or if used in dialog allow __str__ format
            if node.ev[key].name == evname or str(node.ev[key]) == evname:
                return key
        return None
        
        
    def node_exists (self, node):
        if node in self.nodes.keys():
            return True
        return False

    
# Singleton for the DeviceManager
track_view_manager = TrackViewManager()