from vlcbserver.extensions import vlcb
from vlcbserver.vlcb_bridge import send_data



# Issues a discover request via cbus
def discover ():

    vlcb_cmd = vlcb.discover()
    send_data(
        {
            'vlcb': vlcb_cmd,
            'dev_type': "vlcb",
            'action': "discover"
        }
    )
    # Return success just means successfully sent to the controller
    # Does not guarentee the devices received it
    return {"status": "success"}