import time
import re
import secrets
import hashlib
import json
from flask import current_app, flash, request, session, redirect, render_template, url_for, abort, jsonify
from flask_login import LoginManager, UserMixin, login_user, login_required, current_user, logout_user
from urllib.parse import urlparse
from werkzeug.security import generate_password_hash, check_password_hash
from strip_tags import strip_tags
from email_validator import validate_email, EmailNotValidError
import threading
import logging, os
import vlcbserver
from vlcbserver.vlcb_bridge import send_data, get_data
from vlcbserver.railway.device.deviceutils import discover
from vlcbserver.core.models import User, db
from vlcbserver.core.utils import role_required
from vlcbserver.constants import ROLES
from vlcbserver.railway.device import devicemanager
from vlcbserver.railway.device.devicemanager import device_manager
from vlcbserver.railway.trackview.trackviewmanager import track_view_manager
from . import node_blueprint


###################################################
# Nodes displays devices (eg. VLCB) as well as other
# interactive elements (eg. GUI objects)
# Node refers to all, but devices is specifically
# hardware (eg. CBUS/VLCB) devices
###################################################


# Secure Admin Blueprint by default
# This means it doesn't need a @login_required / @role_required('operator')
# before each method. Note only applies to the loco blueprint
@node_blueprint.before_request
def check_operator_access():
    # Check if the user is logged in
    if not current_user.is_authenticated:
        # Redirect to login page, passing the page they tried to access as a 'next' parameter
        return redirect(url_for('auth.login', next=request.url))
    
    # Check if the user has the operator permissions
    if not current_user.is_operator():
        # Redirect to home page with permission error message
        flash ("<p>You require operator permission to be able to access this feature.</p><p>Please contact an administrator to request additional permissions.</p>")
        return redirect(url_for('home.index'))

# Default page is the nodes list
@node_blueprint.route('/')
@node_blueprint.route('/nodes')
def list_nodes():
    """Initial full page load."""
    context = get_nodes_context()
    return render_template('node/nodes.html', **context)



@node_blueprint.route('/refreshnodes')
def refresh_nodes():
    """HTMX polling and manual refresh endpoint."""
    context = get_nodes_context()

    # Compare client's current DOM hash with the server's current state hash
    client_hash = request.args.get('state_hash')
    if client_hash and client_hash == context['state_hash']:
        return '', 204  # No changes -> HTMX leaves DOM completely untouched

    return render_template('node/nodes_display.html', **context)


@node_blueprint.route('/discoverrefreshnodes')
def discover_refresh_nodes():
    ## Issues a discovery first
    # Unlikely to compelete before refresh - which will wait on next timed refresh
    discover()
    # From a discover always regenerate the context
    # If not devices then provide a status
    context = get_nodes_context()
    if not context['devices']: 
        context['device_status'] = "Discovering new devices"
    return render_template('node/nodes_display.html', **context)


@node_blueprint.route('/device')
def show_device():
    """Initial full page load for a single device."""
    device_id = request.args.get('id', type=int)
    if device_id is None:
        return redirect(url_for('.list_nodes'))

    context = get_device_context(device_id)
    if context is None:
        return redirect(url_for('.list_nodes'))

    return render_template('node/device.html', **context)


@node_blueprint.route('/refreshdevice')
def refresh_device():
    """HTMX polling and manual refresh endpoint for a single device."""
    device_id = request.args.get('id', type=int)
    if device_id is None:
        return '', 204

    context = get_device_context(device_id)
    if context is None:
        return '', 204

    # Compare client's current DOM hash with the server's current state hash
    client_hash = request.args.get('state_hash')
    if client_hash and client_hash == context['state_hash']:
        return '', 204  # No changes -> HTMX leaves DOM completely untouched

    return render_template('node/device_display.html', **context)


@node_blueprint.route('/discoverrefreshdevice')
def discover_refresh_device():
    """Issues a discovery and forces a refresh of the device display."""
    device_id = request.args.get('id', type=int)
    if device_id is None:
        return '', 204

    # Unlikely to complete before refresh - will update on next timed refresh
    discover()

    context = get_device_context(device_id)
    if context is None:
        return '', 204

    if not context['events']:
        context['device_status'] = "Discovering device events"

    return render_template('node/device_display.html', **context)


@node_blueprint.route('/setevent')
def set_event_state():
    pass

####################################################
# Helper functions
####################################################

""" Display - holds hash of page sent to only refresh when there are changes """
def get_nodes_context():
    """Fetches loco lists and calculates a deterministic state hash."""
    available_devices = device_manager.get_list_devices()

    track_view_nodes = track_view_manager.get_nodes_list_dict()
    #print (f"Routes: Nodes are: {track_view_nodes}")

    # Convert to JSON string to hash the current state
    # (If using objects/dataclasses, convert to dicts or tuples first)
    state_str = json.dumps({"avail": available_devices, "track_view_nodes": track_view_nodes}, sort_keys=True)
    # The hash is just used to check whether to refresh the page - not for security
    state_hash = hashlib.md5(state_str.encode('utf-8'), usedforsecurity=False).hexdigest()

    return {
        "devices": available_devices,
        "track_view_nodes": track_view_nodes,
        "state_hash": state_hash
    }


def get_device_context(device_id):
    """Fetches a single device and its events, returning a deterministic state hash."""
    device = device_manager.get_device_by_id(device_id)
    if device is None:
        return None

    device_data = {
        'name': device.name,
        'node_id': device.node_id,
        'can_id': device.can_id,
        'mode': device.mode,
        'manuf': device.manuf_string(),
        'event_num': device.ev_num_string(),
    }

    evs = device.get_all_evs()
    event_list = []
    for ev in evs:
        event_list.append({
            'name': ev.get_name(),
            'id': ev.ev_id,
            'value': ev.en,
            'long': ev.is_long(),
            'state': ev.get_state(),
        })

    # Convert to JSON string to hash the current state
    state_str = json.dumps(
        {"device": device_data, "events": event_list},
        sort_keys=True,
        default=str  # Safety fallback if any event values/states aren't standard JSON types
    )
    state_hash = hashlib.md5(state_str.encode('utf-8'), usedforsecurity=False).hexdigest()

    return {
        "device": device_data,
        "events": event_list,
        "event_list": event_list,  # Kept for compatibility if device.html uses event_list
        "state_hash": state_hash,
    }