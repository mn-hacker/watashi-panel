"""Serve the built dashboard SPA from inside the panel.

The build lives in ``dashboard-spa/dist`` under the panel root. The panel opens
it at ``/<proxy_path>/admin/`` (where the old dashboard lived), and its index
asks for ``./assets/...`` and ``./panel/...`` next to that address, so two
rules are enough. Both sit behind the panel's own sign in and the page
permission gate, exactly like the old pages.
"""
import os

from flask import abort, send_from_directory

from watashipanel.auth import login_required

SPA_DIR_ENV = 'WATASHI_SPA_DIR'
SPA_BUILD_REL = os.path.join('dashboard-spa', 'dist')


def spa_dir():
    """The folder that holds index.html, or None when this panel has no SPA."""
    env = os.environ.get(SPA_DIR_ENV)
    if env and os.path.isfile(os.path.join(env, 'index.html')):
        return env
    # panel/spa.py -> panel -> watashipanel -> src -> <panel root>
    panel_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    for base in (panel_root, os.getcwd()):
        candidate = os.path.join(base, SPA_BUILD_REL)
        if os.path.isfile(os.path.join(candidate, 'index.html')):
            return candidate
    return None


def spa_index_response():
    """The SPA shell, or None when the build is not installed."""
    folder = spa_dir()
    if not folder:
        return None
    response = send_from_directory(folder, 'index.html')
    response.headers['Cache-Control'] = 'no-cache'
    return response


def init_app(app):
    @login_required()
    def spa_asset(path):
        folder = spa_dir()
        if not folder:
            abort(404)
        return send_from_directory(os.path.join(folder, 'assets'), path)

    @login_required()
    def spa_fragment(path):
        folder = spa_dir()
        if not folder:
            abort(404)
        response = send_from_directory(os.path.join(folder, 'panel'), path)
        if path.endswith('.html'):
            response.headers['Cache-Control'] = 'no-cache'
        return response

    app.add_url_rule('/<proxy_path>/admin/assets/<path:path>', 'spa_asset', spa_asset)
    app.add_url_rule('/<proxy_path>/admin/panel/<path:path>', 'spa_fragment', spa_fragment)
