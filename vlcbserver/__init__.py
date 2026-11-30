import sys
from flask import Flask, current_app, request, jsonify, redirect, url_for, make_response
from flask_wtf.csrf import CSRFProtect
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from werkzeug.middleware.proxy_fix import ProxyFix
from sqlalchemy.exc import OperationalError
from sqlalchemy import inspect
import time
import logging, os
import random
import string
import secrets
from .core.models import db, User
from .logging_config import setup_logging
from .core.utils import log_http_request, forbidden_error

# Create App and enable login manager for user authentication

# The login_manager is used as a decorator for requests for login
# This allows the decorator to be used anywhere in this file.
login_manager = LoginManager()

# Callback function from LoginManager
@login_manager.request_loader
def load_user_from_request(request):
    api_key = request.headers.get('X-API-Key')
    #API key moved to DB
    #server_api_key = current_app.config.get("api_key")

    # If no api_key received then ignore request
    # Very basic check that it's at least 10 characters - should in fact be much more
    if not api_key or len(api_key) < 10:
        # Don't print due to possible false requests
        return None

    # Now convert to hashed key which is used to check against database
    hashed_key = User.api_to_hash(api_key)

    # get database user based on API key
    user = db.session.execute(
            db.select(User).filter_by(api_key=hashed_key)
        ).scalar_one_or_none()

    if user:
        logging.info(f"AUTH SUCCESS (API): Token authenticated for user '{user.username}' from from {request.remote_addr}.")
        return user
    else:
        # if API key included but invalid then a warning
        # as likely client / server misconfiguration 
        logging.warning(f"AUTH FAIL (API): Invalid API token provided from from {request.remote_addr}.")
    return None

@login_manager.user_loader
def load_user(user_id):
    # Flask-Login passes the user_id as a string from the session cookie.
    # We cast it to an int because our database primary key is an Integer.
    # db.session.get() is the modern SQLAlchemy way to fetch by primary key.
    return db.session.get(User, int(user_id))

@login_manager.unauthorized_handler
def unauthorized():
    """Routes unauthenticated traffic based on what they asked for."""
    
    # Log the IP and the endpoint they tried to access
    logging.warning(f"AUTH FAIL (Unauthorized): Attempted access to '{request.path}' from {request.remote_addr}.")

    # Path A: The automated script forgot its API key
    if request.path.startswith('/api/'):
        # Return a machine-readable HTTP 401 error
        return jsonify({"error": "Unauthorized. Missing or invalid X-API-Key."}), 401

    # Catch HTMX requests and force a full-page redirect to login
    if request.headers.get('HX-Request'):
        response = make_response()
        response.headers['HX-Redirect'] = url_for('auth.login')
        return response
    
    # Path B: A user tried to access /dashboard without logging in
    # Redirect them to the HTML login page, and remember where they were trying to go
    return redirect(url_for('auth.login', next=request.path))



# Should always run with csrf=True
# csrf_enable=False is only included for testing purposes (disables CSRF)
# debug = True (include debug messages in log - eg Testing)
# debug = False - minimum INFO messages are logged
def create_app(config):
   
    #if csrf_enable:
    csrf = CSRFProtect()
    app = Flask(
        __name__
        )

    # Allow ProxyFix - if using Nginx
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    app.config.update(config)

    setup_logging(app)

    # Bind the SQLAlchemy object to this app instance
    db.init_app(app)

## This can be used for debugging if required
    # @app.before_request
    # def log_raw_request():
    #     # Only print if it's hitting the API to avoid spamming the console
    #     if request.path.startswith('/api'):
    #         print("\n--- INCOMING API REQUEST ---")
    #         print(f"Path:    {request.path}")
    #         print(f"Method:  {request.method}")
    #         print(f"API Key: {request.headers.get('X-API-Key', 'MISSING')}")
    #         print("----------------------------\n")
    
    # If there is a secret_key in the config then use that
    # which will allow persistance across server restarts
    # If not then generate a dynamic one 
    secret_key = app.config.get("secret_key")
    # If secret_key is included and sufficient length then use that
    if secret_key and len(secret_key) >= 32:
        app.secret_key = secret_key
    # otherwise create a dynamic one
    else:
        # Create a secret_key to last whilst the program is running
        # Generates a cryptographically secure random token in hexadecimal format
        print("WARNING: Using a temporary dynamic secret key.\n User sessions will drop on server restart.")
        app.secret_key = secrets.token_hex(32)  

    # Initialise extensions
    csrf.init_app(app)
    login_manager.init_app(app)

    # Register App level routes
    app.after_request(log_http_request)

    # Add User available to all templates
    @app.context_processor
    def inject_models():
        # Everything in this dictionary is automatically 
        # available to every Jinja template
        return {'User': User}

    #Register routes as @requests
    from vlcbserver.blueprints.api import api_blueprint
    from vlcbserver.blueprints.home import home_blueprint
    from vlcbserver.blueprints.auth import auth_blueprint
    from vlcbserver.blueprints.admin import admin_blueprint
    from vlcbserver.blueprints.loco import loco_blueprint
    from vlcbserver.blueprints.node import node_blueprint
    app.register_blueprint(api_blueprint)
    app.register_blueprint(home_blueprint)
    app.register_blueprint(auth_blueprint)
    app.register_blueprint(admin_blueprint)
    app.register_blueprint(loco_blueprint)
    app.register_blueprint(node_blueprint)

    # Exempt the API blueprint from CSRF API calls can POST to it
    # without needing a web session token
    # Only allowed where api key is used where csrf protection not required
    from vlcbserver.blueprints.api.vlcb import api_vlcb_bp
    from vlcbserver.blueprints.api.loco import api_loco_bp
    from vlcbserver.blueprints.api.node import api_node_bp
    from vlcbserver.blueprints.api.stream import api_stream_bp
    csrf.exempt(api_blueprint) # NOSONAR
    csrf.exempt(api_vlcb_bp) # NOSONAR
    csrf.exempt(api_loco_bp) # NOSONAR
    csrf.exempt(api_stream_bp) # NOSONAR

    return app
    

