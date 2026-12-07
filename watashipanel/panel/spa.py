"""Serve the built dashboard SPA from inside the panel.

The build lives in ``dashboard-spa/dist`` under the panel root. The panel opens
it at ``/<proxy_path>/admin/`` (where the old dashboard lived), and its index
asks for ``./assets/...`` and ``./panel/...`` next to that address, so two
rules are enough. Both sit behind the panel's own sign in and the page
permission gate, exactly like the old pages.
"""
import os

from flask import abort, g, jsonify, send_from_directory

from watashipanel.auth import login_required

SPA_DIR_ENV = 'WATASHI_SPA_DIR'
SPA_BUILD_REL = os.path.join('dashboard-spa', 'dist')

# watashi v12.3.5xdev: the page the SPA asks for each address, and the capability
# that opens it in the menu. The SPA asks the panel for these at run time, so a
# page is always the real page of this server and never a copy saved at build time.
SPA_PAGES = {
    'dashboard': 'admin.Dashboard:fragment',
    'monitoring': 'admin.MonitoringAdmin:index',
    'usage': 'admin.UsageAdmin:index',
    'users': 'flask.user.index_view',
    'admins': 'flask.adminuser.index_view',
    'account': 'admin.AccountAdmin:index',
    'domains': 'flask.domain.index_view',
    'proxies': 'admin.ProxyAdmin:index',
    'health': 'admin.ConfigHealthAdmin:index',
    'tunnels': 'admin.TunnelAdmin:index',
    'nodes': 'admin.NodesAdmin:index',
    'settings': 'admin.SettingAdmin:index',
    'actions': 'admin.Actions:index',
    'backup': 'admin.Backup:index',
    'cores': 'admin.CoreAdmin:index',
    'api': 'admin.ApiAdmin:index',
    'personalize': 'admin.PersonalizeAdmin:index',
    'userpage': 'admin.UserPageAdmin:index',
}

SPA_CAPS = {
    'dashboard': 'dashboard',
    'monitoring': 'monitoring',
    'usage': 'usage',
    'users': 'users',
    'admins': 'admins',
    'account': 'account',
    'domains': 'domains',
    'proxies': 'proxies',
    'health': 'proxies',
    'tunnels': 'tunnel',
    'nodes': 'settings',
    'settings': 'settings',
    'actions': 'actions',
    'backup': 'backup',
    'cores': 'settings',
    'api': 'account',
}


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

    @login_required()
    def spa_routes():
        """Where each SPA page lives on this panel (proxy path and child panels included)."""
        from watashipanel.hutils.flask import hurl_for
        from watashipanel.models.admin_perms import ws_can

        pages = {}
        caps = {}
        for key, endpoint in SPA_PAGES.items():
            try:
                pages[key] = hurl_for(endpoint)
            except BaseException:
                continue
            cap = SPA_CAPS.get(key)
            caps[key] = True if cap is None else bool(ws_can(cap))
        return jsonify({'pages': pages, 'caps': caps})

    @login_required()
    def spa_shell():
        """The signed in admin and the menu doors, for the SPA's own chrome."""
        from watashipanel.panel.common import ws_avatar_index, ws_avatar_letter, ws_avatar_url

        account = getattr(g, 'account', None)
        return jsonify({
            'name': getattr(account, 'name', '') or '',
            'username': getattr(account, 'username', '') or '',
            'photo': ws_avatar_url(),
            'letter': ws_avatar_letter(),
            'avatar': ws_avatar_index(),
        })

    app.add_url_rule('/<proxy_path>/admin/spa/routes.json', 'spa_routes', spa_routes)
    app.add_url_rule('/<proxy_path>/admin/spa/shell.json', 'spa_shell', spa_shell)
