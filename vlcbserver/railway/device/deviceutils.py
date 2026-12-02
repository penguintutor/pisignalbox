from vlcbserver.extensions import vlcb
#from vlcbserver.vlcb_bridge import send_data
import vlcbserver.vlcb_bridge as vlcb_bridge



# Issues a discover request via cbus
def discover ():

    vlcb_cmd = vlcb.discover()
    vlcb_bridge.send_data(
        {
            'vlcb': vlcb_cmd,
            'dev_type': "vlcb",
            'action': "discover"
        }
    )
    # Return success just means successfully sent to the controller
    # Does not guarentee the devices received it
    return {"status": "success"}


def discover_evn (device_id):
    vlcb_cmd = vlcb.discover_evn(device_id)
    vlcb_bridge.send_data(
        {
            'vlcb': vlcb_cmd,
            'dev_type': "vlcb",
            'device_id': device_id,
            'action': "discover_evn"
        }
    )
    # Return success just means successfully sent to the controller
    # Does not guarentee the devices received it
    return {"status": "success"}

def discover_nevn (device_id):
    vlcb_cmd = vlcb.discover_nevn(device_id)
    vlcb_bridge.send_data(
        {
            'vlcb': vlcb_cmd,
            'dev_type': "vlcb",
            'device_id': device_id,
            'action': "discover_nevn"
        }
    )
    # Return success just means successfully sent to the controller
    # Does not guarentee the devices received it
    return {"status": "success"}

def discover_nerd (device_id):
    vlcb_cmd = vlcb.discover_nerd(device_id)
    vlcb_bridge.send_data(
        {
            'vlcb': vlcb_cmd,
            'dev_type': "vlcb",
            'device_id': device_id,
            'action': "discover_nerd"
        }
    )
    # Return success just means successfully sent to the controller
    # Does not guarentee the devices received it
    return {"status": "success"}