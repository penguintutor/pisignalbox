from flask import Blueprint, send_from_directory, jsonify, request, current_app, stream_with_context, Response
from flask_login import LoginManager, UserMixin, login_user, login_required, current_user, logout_user
from pathlib import Path
import queue
from vlcbserver.core.utils import to_binary
from vlcbserver.settings import get_data_dirs
from vlcbserver.extensions import vlcb
from vlcbserver.vlcb_bridge import send_data
from vlcbserver.railway.device import devicemanager
from vlcbserver.railway.device.devicemanager import device_manager
from vlcbserver.railway.device.deviceutils import discover
from vlcbserver.railway.loco import locomanager
from vlcbserver.railway.loco.locomanager import loco_manager
from vlcbserver.sse_broadcaster import announcer


# No url_prefix, it is applied when registering (see __init__.py)
api_node_bp = Blueprint('node', __name__)

@api_node_bp.before_request
def check_api_operator_access():
    # Check if the user is logged in
    if not current_user.is_authenticated:
        return jsonify({
            "status": "error",
            "message": "Authentication required to access this API endpoint."
        }), 401
    
    # Check if the user has operator permissions
    if not current_user.is_operator():
        return jsonify({
            "status": "error",
            "message": "Operator permission is required."
        }), 403

# ==========================================================
# API node / device methods
# All devices are treated the same whether physical or not
# So just the standard /api/node functionality
# ==========================================================



@api_node_bp.route('/', methods=['GET', 'POST'])
def get_devices():
    device_list = device_manager.get_list_devices()
    return jsonify({"status": "success", "data": device_list})


@api_node_bp.route('/details', methods=['GET', 'POST'])
def details():
    # Try JSON body first (for POST fetch requests)
    data = request.get_json(silent=True) or {}
    # Check JSON first, then fall back to reque"/home/stewart/pisignalbox/guiclient/loco/ui_loco.py", line 37st.values (covers GET)
    device_id = data.get("device_id") or request.values.get("device_id")

    # Todo fully implement this
    device_details = {}


    #print (f"API loco Returning loco details {loco_details}")
    return jsonify(device_details)


@api_node_bp.route('/discover', methods=['GET', 'POST'])
def discover_nodes():
    return (jsonify(discover()))



@api_node_bp.route('/image', methods=['GET', 'POST'])
def image():
    # Try JSON body first (for POST fetch requests)
    data = request.get_json(silent=True) or {}
    # Check JSON first, then fall back to request.values (covers GET)
    filename = data.get("filename") or request.values.get("filename")

    if filename:
        # Filename is local ref - but could be in any data directory
        # cycle through the directories until find one (reverse direction as 
        # later override earlier)
        for dir in reversed(get_data_dirs()):
            # Add this dir to the filename - if it exists then immediately return
            loco_dir = dir / "locos"
            full_path = loco_dir / filename
            if full_path.is_file():
                # Send from dictionary ensures that the filename doesn't perform
                # any path traversal
                return send_from_directory(loco_dir, filename)
    # Reach here - either no filename supplied, or not found, so use default
    filename = "default-loco-image.png"
    static_dir = Path(current_app.config.get('BASE_DIR')).resolve() / "static"
    return send_from_directory(static_dir, filename)



################################################
# helper functions - moved to deviceutils
# ##############################################



