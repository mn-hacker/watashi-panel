# watashi v12.3.40dev: the old project name was taken out of this file (names, paths and links only)
"""Every address of this panel a script may call, gathered in one place.

watashi v12.2.130aq: the panel shipped a raw OpenAPI page and nothing else.
It listed the parent and child machinery beside the two calls a telegram bot
actually needs, said nothing about how a key is sent, and was English only.
People asked their provider instead. This module is the catalogue the API
page draws: it knows nothing about html, so it can be read and tested on its
own.
"""
from flask import g, request
from flask_babel import gettext as _

from watashipanel.models import ConfigEnum, hconfig

# The modes that may call a group. 'user' means the key of a customer, not
# of an admin, so an admin key is refused there and the other way round.
OWNER = ('super_admin',)
ADMINS = ('super_admin', 'admin')
EVERY_ADMIN = ('super_admin', 'admin', 'agent')
CUSTOMER = ('user',)
# A row of the matrix mode: called with the key of the panel on the other
# side, not with the key of any admin or customer of this panel.
NODE = ('node',)

MODE_WORDS = {
    'super_admin': 'Owner',
    'admin': 'Admin',
    'agent': 'Agent',
    'user': 'Customer',
    'node': 'Panel key',
}

# A sentence gets a persian translation. A token a machine reads - a field
# kind, a json answer, the name of a protocol - is the same in every
# language, so it is handed over untouched instead of being "translated"
# into itself.
RAW_WORDS = (
    'uuid', 'Ping', 'Auto', 'Sing-Box',
    '{"version": "..."}', '{"msg": "PONG"}', '{"uuid": "...", "name": "..."}',
    'fa or en.', 'super_admin, admin or agent.',
    'no_reset, monthly, weekly or daily.',
    'all, android, ios, windows, linux, mac or auto.',
    'YYYY-MM-DD HH:MM:SS.',
)


def word(text):
    """Translates a sentence and leaves a machine token alone."""
    if not text or text in RAW_WORDS:
        return text or ''
    return _(text)


METHOD_TONE = {
    'GET': 'green',
    'POST': 'blue',
    'PATCH': 'orange',
    'PUT': 'orange',
    'DELETE': 'red',
    'HEAD': 'grey',
}


def _row(key, method, path, title, note, roles, params=(), body=(), gives='', base=''):
    return {
        'key': key,
        'method': method,
        'path': path,
        'title': title,
        'note': note,
        'roles': list(roles),
        'params': [dict(p) for p in params],
        'body': list(body),
        'gives': gives,
        'base': base,
    }


# ------------------------------------------------------------- the book
def raw_book():
    """The catalogue itself, in plain english, with no request behind it."""
    return [
        {
            'id': 'panel',
            'name': 'Panel',
            'note': 'Is the panel up, and which version is it.',
            'icon': 'fa-solid fa-server',
            'base': 'admin',
            'rows': [
                _row('panel-info', 'GET', 'api/v2/panel/info/',
                     'Panel version',
                     'The version this panel runs. The cheapest call to prove a key works.',
                     EVERY_ADMIN, gives='{"version": "..."}'),
                _row('panel-ping', 'GET', 'api/v2/panel/ping/',
                     'Ping',
                     'Answers pong. Also answers POST, PUT, PATCH and DELETE, so a health check can use any of them.',
                     EVERY_ADMIN, gives='{"msg": "PONG"}'),
            ],
        },
        {
            'id': 'admin',
            'name': 'Admin API',
            'note': 'What a reseller panel or a telegram bot needs: read, add, change and remove customers.',
            'icon': 'fa-solid fa-user-shield',
            'base': 'admin',
            'rows': [
                _row('admin-me', 'GET', 'api/v2/admin/me/',
                     'Who am I',
                     'The admin the key belongs to: name, mode, quota and the parent admin.',
                     EVERY_ADMIN),
                _row('admin-status', 'GET', 'api/v2/admin/server_status/',
                     'Server status',
                     'Processor, memory, disk, the five heaviest processes, latency, and the daily usage history of this admin.',
                     EVERY_ADMIN,
                     params=[{'name': 'admin_id', 'kind': 'query',
                              'note': 'Whose history to read. Yours by default.'}]),
                _row('users-list', 'GET', 'api/v2/admin/user/',
                     'List the customers',
                     'Every customer this admin may see. An agent sees only their own.',
                     EVERY_ADMIN),
                _row('users-add', 'POST', 'api/v2/admin/user/',
                     'Add a customer',
                     'Makes a customer. Leave the uuid out and the panel makes one. Only name is required.',
                     EVERY_ADMIN,
                     body=['name', 'usage_limit_GB', 'package_days', 'mode', 'comment',
                           'telegram_id', 'lang', 'enable'],
                     gives='{"uuid": "...", "name": "..."}'),
                _row('user-one', 'GET', 'api/v2/admin/user/{uuid}/',
                     'One customer',
                     'Everything about one customer: usage, days left, keys, when they were last online.',
                     EVERY_ADMIN),
                _row('user-patch', 'PATCH', 'api/v2/admin/user/{uuid}/',
                     'Change a customer',
                     'Send only the fields you want changed. Sending start_date as null restarts the package.',
                     EVERY_ADMIN,
                     body=['name', 'usage_limit_GB', 'package_days', 'mode', 'comment',
                           'current_usage_GB', 'start_date', 'telegram_id', 'lang', 'enable']),
                _row('user-del', 'DELETE', 'api/v2/admin/user/{uuid}/',
                     'Remove a customer',
                     'Removes the customer and every config of theirs.',
                     EVERY_ADMIN),
                _row('admins-list', 'GET', 'api/v2/admin/admin_user/',
                     'List the admins',
                     'The admins under this one. An agent cannot call it.',
                     ADMINS),
                _row('admins-add', 'POST', 'api/v2/admin/admin_user/',
                     'Add an admin',
                     'Makes a reseller. mode is one of super_admin, admin or agent.',
                     ADMINS,
                     body=['name', 'mode', 'can_add_admin', 'lang', 'comment',
                           'telegram_id', 'max_users', 'max_active_users', 'data_limit']),
                _row('admin-one', 'GET', 'api/v2/admin/admin_user/{uuid}/',
                     'One admin', 'Everything about one admin.', ADMINS),
                _row('admin-patch', 'PATCH', 'api/v2/admin/admin_user/{uuid}/',
                     'Change an admin', 'Send only the fields you want changed.', ADMINS,
                     body=['name', 'mode', 'can_add_admin', 'max_users', 'data_limit']),
                _row('admin-del', 'DELETE', 'api/v2/admin/admin_user/{uuid}/',
                     'Remove an admin', 'Removes the admin.', ADMINS),
                _row('log-get', 'GET', 'api/v2/admin/log/',
                     'Read a log file',
                     'One file out of the system log folder, as html.',
                     OWNER,
                     params=[{'name': 'file', 'kind': 'query', 'note': 'The file name. Required.'},
                             {'name': 'domain', 'kind': 'query', 'note': 'Only the lines of one domain.'}]),
                _row('log-post', 'POST', 'api/v2/admin/log/',
                     'Read a log file (form body)',
                     'The same file as the row above, read from a form body instead of the query string. Both methods answer the same html.',
                     OWNER, body=['file', 'domain']),
                _row('usage-update', 'GET', 'api/v2/admin/update_user_usage/',
                     'Refresh the usage',
                     'Reads the usage off the cores right now instead of waiting for the timer.',
                     OWNER),
                _row('all-configs', 'GET', 'api/v2/admin/all-configs/',
                     'Every setting of the panel',
                     'The whole configuration as the installer sees it. Large, and it carries secrets.',
                     OWNER),
            ],
        },
        {
            'id': 'user',
            'name': 'Customer API',
            'note': 'Called with the key of a customer, not of an admin. This is what an app or a bot shows a customer about their own account.',
            'icon': 'fa-solid fa-user',
            'base': 'user',
            'rows': [
                _row('me', 'GET', 'api/v2/user/me/',
                     'The account',
                     'Name, how much is used, how much is left, days remaining, brand and the telegram bot link.',
                     CUSTOMER),
                _row('me-patch', 'PATCH', 'api/v2/user/me/',
                     'Change the account',
                     'The only two things a customer may change about themselves.',
                     CUSTOMER, body=['language', 'telegram_id']),
                _row('user-configs', 'GET', 'api/v2/user/all-configs/',
                     'Every config',
                     'One row per config: name, domain, protocol, transport, security and the link itself.',
                     CUSTOMER),
                _row('user-mtproxies', 'GET', 'api/v2/user/mtproxies/',
                     'Telegram proxies',
                     'The mtproto links of this account. 404 when telegram proxy is off.',
                     CUSTOMER),
                _row('user-short', 'GET', 'api/v2/user/short/',
                     'A short link',
                     'A short address for the customer page, and how many seconds it lives.',
                     CUSTOMER),
                _row('user-apps', 'GET', 'api/v2/user/apps/',
                     'The apps',
                     'Every client app for one platform, with the download links and the deep link that imports the subscription.',
                     CUSTOMER,
                     params=[{'name': 'platform', 'kind': 'query',
                              'note': 'all, android, ios, windows, linux, mac or auto.'}]),
            ],
        },
        {
            'id': 'sub',
            'name': 'Subscription links',
            'note': 'No key and no header: the uuid of the customer is the address itself. This is what a client app is handed.',
            'icon': 'fa-solid fa-link',
            'base': 'sub',
            'rows': [
                _row('sub-auto', 'GET', 'auto/',
                     'Auto',
                     'Reads the app asking and answers in the format that app understands. A browser gets the customer page, an app its config. The one link to hand out.',
                     CUSTOMER),
                _row('sub-page', 'GET', 'new/',
                     'The customer page',
                     'The page a customer opens in a browser to pick an app and copy their links.',
                     CUSTOMER),
                _row('sub-all', 'GET', 'all.txt',
                     'Plain list',
                     'Every config as text, one per line.',
                     CUSTOMER,
                     params=[{'name': 'mode', 'kind': 'query', 'note': 'new or old.'},
                             {'name': 'name', 'kind': 'query', 'note': 'The name the app shows.'}]),
                _row('sub-plain', 'GET', 'sub/',
                     'Text links',
                     'The same links without base64, one per line.',
                     CUSTOMER),
                _row('sub-b64', 'GET', 'sub64/',
                     'Base64 list', 'The same list, base64 encoded, for older v2ray apps.', CUSTOMER),
                _row('sub-xray', 'GET', 'xray/',
                     'Xray json',
                     'The whole profile as the json an Xray client imports.',
                     CUSTOMER),
                _row('sub-clash', 'GET', 'clash/meta/all.yml',
                     'Clash and Meta',
                     'A yaml profile. Use clash/all.yml for plain Clash and meta for Mihomo.',
                     CUSTOMER),
                _row('sub-clash-proxies', 'GET', 'clash/proxies.yml',
                     'Only the proxies',
                     'Just the proxies block, for a profile of their own. clash/meta/proxies.yml for Mihomo.',
                     CUSTOMER),
                _row('sub-clash-plain', 'GET', 'clash/all.yml',
                     'Clash (plain)',
                     'The yaml profile for plain Clash. clash/{type}.yml takes the same type names, and clash/meta/{type}.yml gives the Mihomo version.',
                     CUSTOMER),
                _row('sub-clashmeta', 'GET', 'clashmeta/',
                     'Mihomo by its own address',
                     'The same yaml as clash/meta/all.yml, for clients that ask for a mihomo link directly.',
                     CUSTOMER),
                _row('sub-singbox', 'GET', 'full-singbox.json',
                     'Sing-Box', 'The whole profile as sing-box json. singbox/ is the same file under a shorter name.', CUSTOMER),
                _row('sub-singbox-ssh', 'GET', 'singbox-ssh/',
                     'Sing-Box with ssh',
                     'The sing-box json with the ssh tunnels of the account added. Answers that the ssh server is disabled when it is off.',
                     CUSTOMER),
                _row('sub-ua', 'GET', 'ua',
                     'Echo the user agent',
                     'Debug: answers with the user agent the panel saw. Handy to check what an app sends.',
                     CUSTOMER),
                _row('sub-wg', 'GET', 'wireguard',
                     'WireGuard file', 'The tunnel as a .conf file. No v2ray app can read it.', CUSTOMER),
                _row('sub-awg', 'GET', 'amnezia',
                     'AmneziaWG file', 'The AmneziaWG tunnel as a .conf file.', CUSTOMER),
                _row('sub-mieru', 'GET', 'mieru',
                     'Mieru file', 'The whole account as the json the Mieru client reads.', CUSTOMER),
                _row('sub-configs', 'GET', 'configs',
                     'The configs page', 'The page a customer opens to take one config at a time.', CUSTOMER),
                _row('sub-tunnels', 'GET', 'tunnels/',
                     'Tunnel configs',
                     'The wireguard, amnezia and mieru tunnels of the account in one answer, for the page that installs them.',
                     CUSTOMER),
                _row('sub-offline', 'GET', 'offline.html',
                     'The offline page',
                     'The page a customer is shown when this panel cannot reach the core or the network.',
                     CUSTOMER),
                _row('sub-uuid-api', 'GET', 'api/v2/user/me/',
                     'Customer API with the uuid in the address',
                     'The customer API also answers under the customer uuid instead of the Watashi-API-Key header. Same rows as the Customer API group, no header.',
                     CUSTOMER),
            ],
        },
        {
            'id': 'parent',
            'name': 'Parent API',
            'note': 'The half of the matrix mode the parent panel answers. A row for the panel key is called with the key of the child, which the parent knows once the child registers.',
            'icon': 'fa-solid fa-sitemap',
            'base': 'admin',
            'rows': [
                _row('parent-status', 'POST', 'api/v2/parent/status/',
                     'Does this child exist',
                     'A child asks with its unique id before it registers; the answer is whether the parent already holds such a child.',
                     NODE, body=['child_unique_id'], gives='{"existance": true}'),
                _row('parent-register', 'PUT', 'api/v2/parent/register/',
                     'Register a child',
                     'The child hands over its whole panel: admins, customers, domains, configs and proxies. The parent answers with its own customers and admins, so both sides start even.',
                     OWNER, body=['unique_id', 'name', 'mode', 'panel_data'],
                     gives='{"parent_unique_id": "...", "users": [], "admin_users": []}'),
                _row('parent-sync', 'PUT', 'api/v2/parent/sync/',
                     'Sync a child',
                     'The child pushes the domains, configs and proxies it holds; the parent answers with the full list of customers and admins. At least one of the three lists is required.',
                     NODE, body=['domains', 'proxies', 'hconfigs']),
                _row('parent-usage', 'PUT', 'api/v2/parent/usage/',
                     'Push the usage',
                     'The child reports what every customer has spent; the parent adds only the increase and answers with the usage it now holds.',
                     NODE, body=['usages']),
            ],
        },
        {
            'id': 'child',
            'name': 'Child API',
            'note': 'The half of the matrix mode the child panel answers. A row for the panel key is called with the key of the parent, which the child holds once it registers.',
            'icon': 'fa-solid fa-network-wired',
            'base': 'admin',
            'rows': [
                _row('child-register', 'POST', 'api/v2/child/register-parent/',
                     'Register with a parent',
                     'Makes this panel a child of a parent. parent_panel is the address of the parent, apikey the key of an owner there. The panel must be standalone or a child already.',
                     OWNER, body=['parent_panel', 'name', 'apikey']),
                _row('child-sync', 'POST', 'api/v2/child/sync-parent/',
                     'Sync now',
                     'Pulls everything the parent holds and rewrites the local data with it. The parent may call it, and so may an owner of this panel.',
                     NODE),
                _row('child-status', 'POST', 'api/v2/child/status/',
                     'Status',
                     'Runs the status command on this panel and answers ok. The parent calls it to see whether the child is alive.',
                     NODE),
                _row('child-restart', 'POST', 'api/v2/child/restart/',
                     'Restart the services',
                     'Restarts the services of this panel.',
                     NODE),
                _row('child-apply', 'POST', 'api/v2/child/apply-config/',
                     'Apply the config',
                     'Rebuilds the running config from the database, without a full install.',
                     NODE),
                _row('child-install', 'POST', 'api/v2/child/install/',
                     'Install',
                     'Runs the installer again. With full set, it installs everything from the start.',
                     NODE, body=['full']),
                _row('child-usage', 'POST', 'api/v2/child/update-usage/',
                     'Refresh the usage',
                     'Reads the usage off the cores of this panel right now.',
                     NODE),
            ],
        },
        {
            'id': 'v1',
            'name': 'Old API (v1)',
            'note': 'Kept so old bots keep working. Owner only, and every answer is a flat dictionary. Write new code against v2.',
            'icon': 'fa-solid fa-box-archive',
            'base': 'admin',
            'rows': [
                _row('v1-users', 'GET', 'api/v1/user/',
                     'Customers',
                     'Every customer, or one of them when uuid is given.',
                     OWNER,
                     params=[{'name': 'uuid', 'kind': 'query', 'note': 'One customer instead of all.'}]),
                _row('v1-user-add', 'POST', 'api/v1/user/',
                     'Add or change a customer',
                     'One call for both. uuid is required, so the caller decides it.',
                     OWNER, body=['uuid', 'name', 'usage_limit_GB', 'package_days', 'mode']),
                _row('v1-user-del', 'DELETE', 'api/v1/user/',
                     'Remove a customer', 'The uuid goes in the query string.', OWNER,
                     params=[{'name': 'uuid', 'kind': 'query', 'note': 'Required.'}]),
                _row('v1-admins', 'GET', 'api/v1/admin/',
                     'Admins', 'Every admin, or one of them when uuid is given.', OWNER,
                     params=[{'name': 'uuid', 'kind': 'query', 'note': 'One admin instead of all.'}]),
                _row('v1-admin-add', 'POST', 'api/v1/admin/',
                     'Add or change an admin',
                     'One call for both. uuid is required, so the caller decides it. mode is super_admin, admin or agent.',
                     OWNER, body=['uuid', 'name', 'mode', 'can_add_admin', 'max_users', 'data_limit']),
                _row('v1-admin-del', 'DELETE', 'api/v1/admin/',
                     'Remove an admin', 'The uuid goes in the query string.', OWNER,
                     params=[{'name': 'uuid', 'kind': 'query', 'note': 'Required.'}]),
                _row('v1-msg', 'POST', 'api/v1/send_msg/',
                     'Send a telegram message', 'Sends a message through the bot of the panel, then the usage text of that customer. id is a name, a uuid or a telegram id.',
                     OWNER, body=['id', 'text']),
                _row('v1-tgbot', 'POST', 'api/v1/tgbot/',
                     'The telegram webhook',
                     'Telegram posts every update here when the bot of this panel runs on a webhook instead of polling. Only reachable under the owner uuid in the address; the token is checked by the panel.',
                     OWNER, body=['update_id', 'message'], base='sub'),
            ],
        },
        {
            'id': 'pages',
            'name': 'The screens behind the panel',
            'note': 'The json the panel\u2019s own screens read. Not a public contract: it may change with any release, so write against the groups above.',
            'icon': 'fa-solid fa-window-maximize',
            'base': 'admin',
            'rows': [
                _row('page-devices', 'GET', 'monitoring-admin/api/devices',
                     'Devices seen',
                     'The devices and browsers the customers came in with, for the monitoring screen.',
                     EVERY_ADMIN),
                _row('page-online', 'GET', 'monitoring-admin/api/online-status',
                     'Who is online',
                     'The customers connected at this moment, and how many of them.',
                     EVERY_ADMIN),
                _row('page-logs', 'GET', 'monitoring-admin/api/user/{uuid}/logs',
                     'The log of one customer',
                     'What this customer connected to, for the log panel of the monitoring screen.',
                     EVERY_ADMIN),
                _row('page-tunnels', 'GET', 'tunnel/api/tunnels',
                     'Tunnel state',
                     'The tunnels of the panel and whether each one is up, for the tunnel screen.',
                     EVERY_ADMIN),
            ],
        },
        {
            'id': 'openapi',
            'name': 'The spec file',
            'note': 'The machine-readable list the panel has always drawn, plus the old page that shows it.',
            'icon': 'fa-solid fa-file-code',
            'base': 'panel',
            'rows': [
                _row('openapi-json', 'GET', 'api/openapi.json',
                     'The OpenAPI file',
                     'Every rest address with its fields, as json. A client generator or Postman can read it.',
                     EVERY_ADMIN),
                _row('openapi-docs', 'GET', 'api/docs',
                     'The raw OpenAPI page',
                     'The old page in the browser: the same file, drawn with a try-it form.',
                     EVERY_ADMIN),
            ],
        },
    ]


# ------------------------------------------------------ the fields tables
FIELD_BOOK = [
    {
        'id': 'user',
        'name': 'The customer object',
        'rows': [
            ('uuid', 'uuid', 'The key of the customer. Also their API key.'),
            ('name', 'text', 'Required when a customer is made.'),
            ('usage_limit_GB', 'number', 'The quota in gigabytes. 0 means no limit.'),
            ('package_days', 'number', 'How many days the package lasts.'),
            ('current_usage_GB', 'number', 'How much is already spent. Set it to 0 to reset.'),
            ('start_date', 'date', 'YYYY-MM-DD. Null means the package starts on first use.'),
            ('last_reset_time', 'date', 'When the usage was last put back to zero.'),
            ('last_online', 'time', 'YYYY-MM-DD HH:MM:SS.'),
            ('mode', 'text', 'no_reset, monthly, weekly or daily.'),
            ('enable', 'yes or no', 'A switched off customer keeps their configs but cannot connect.'),
            ('is_active', 'yes or no', 'Read only: enabled, still has days and still has quota.'),
            ('comment', 'text', 'Yours to use. The panel never reads it.'),
            ('telegram_id', 'number', 'The telegram account of this customer.'),
            ('lang', 'text', 'fa or en.'),
            ('added_by_uuid', 'uuid', 'The admin who made this customer.'),
        ],
    },
    {
        'id': 'admin',
        'name': 'The admin object',
        'rows': [
            ('uuid', 'uuid', 'The key of the admin. Also their API key.'),
            ('name', 'text', 'Required.'),
            ('mode', 'text', 'super_admin, admin or agent.'),
            ('can_add_admin', 'yes or no', 'Whether this admin may make more admins.'),
            ('parent_admin_uuid', 'uuid', 'Who made this admin.'),
            ('max_users', 'number', 'How many customers this admin may have.'),
            ('max_active_users', 'number', 'How many of them may be active at once.'),
            ('data_limit', 'number', 'The quota of the admin in bytes. 0 means no limit.'),
            ('telegram_id', 'number', 'The telegram account of this admin.'),
            ('lang', 'text', 'fa or en.'),
        ],
    },
]

# What the panel answers when a call goes wrong.
FAULT_BOOK = [
    ('200', 'Done.'),
    ('401', 'No key, or a key this panel does not know.'),
    ('403', 'A real key, but not allowed to do this.'),
    ('404', 'No such customer, admin or address.'),
    ('422', 'The body did not pass the check. The answer says which field.'),
    ('500', 'The panel itself broke. The system log has the reason.'),
]


# ----------------------------------------------------------- the facts
def api_facts():
    """The addresses and the key of whoever is reading the page."""
    try:
        host = request.host
    except Exception:
        host = ''
    try:
        path = str(g.proxy_path or '')
    except Exception:
        path = ''
    try:
        key = str(g.account.uuid or '')
    except Exception:
        key = ''
    try:
        mode = str(getattr(g.account, 'mode', '') or '')
    except Exception:
        mode = ''
    root = ('https://' + host + '/' + path) if (host and path) else ''
    return {
        'host': host,
        'proxy_path': path,
        'root': root,
        'admin_base': root + '/' if root else '',
        'user_base': (root + '/{USER-UUID}/') if root else '',
        'key': key,
        'mode': mode,
        'mode_word': word(MODE_WORDS.get(mode, mode or 'Admin')),
    }


def base_of(base, facts):
    """The address a row hangs from: the admin area, a customer uuid, or the
    panel root itself (the OpenAPI file and the page endpoints live there)."""
    if base == 'sub':
        return facts['user_base']
    if base == 'panel':
        return (facts['root'] + '/') if facts['root'] else ''
    return facts['admin_base']


def curl_of(row, facts):
    """The exact command this row is called with, ready to paste."""
    base = base_of(row.get('base'), facts)
    url = base + row['path']
    bits = ['curl -X ' + row['method'], "'" + url + "'"]
    if row.get('base') != 'sub':
        if 'node' in row['roles']:
            # the key of the panel on the other side, never the reader's own
            bits.append("-H 'Watashi-API-Key: {THE-OTHER-PANEL-KEY}'")
        else:
            bits.append("-H 'Watashi-API-Key: " + (facts['key'] or '{YOUR-API-KEY}') + "'")
    if row['method'] in ('POST', 'PATCH', 'PUT') and row.get('body'):
        bits.append("-H 'Content-Type: application/json'")
        pairs = ', '.join('"' + name + '": "..."' for name in row['body'][:3])
        bits.append("-d '{" + pairs + "}'")
    return ' \\\n  '.join(bits)


def can_call(row, mode):
    """Whether the admin reading the page may call this row with their key."""
    if 'user' in row['roles']:
        # a customer key, which an admin does not have
        return False
    return mode in row['roles']


def api_groups():
    """The whole book, told for the person reading it right now."""
    facts = api_facts()
    out = []
    for group in raw_book():
        rows = []
        for row in group['rows']:
            row = dict(row)
            row['base'] = row.get('base') or group['base']
            row['title'] = word(row['title'])
            row['note'] = word(row['note'])
            row['gives'] = word(row.get('gives'))
            row['tone'] = METHOD_TONE.get(row['method'], 'grey')
            row['who'] = [word(MODE_WORDS.get(one, one)) for one in row['roles']]
            row['mine'] = can_call(row, facts['mode'])
            row['curl'] = curl_of(row, facts)
            row['url'] = base_of(row['base'], facts) + row['path']
            for one in row['params']:
                one['note'] = word(one['note'])
            rows.append(row)
        out.append({
            'id': group['id'],
            'name': word(group['name']),
            'note': word(group['note']),
            'icon': group['icon'],
            'rows': rows,
            'n': len(rows),
        })
    return out


def field_groups():
    return [{'id': one['id'], 'name': word(one['name']),
             'rows': [{'name': n, 'kind': word(k), 'note': word(t)} for n, k, t in one['rows']]}
            for one in FIELD_BOOK]


def fault_rows():
    return [{'code': code, 'note': word(note)} for code, note in FAULT_BOOK]


def docs_url():
    """The raw OpenAPI page, when this panel still draws one."""
    try:
        from watashipanel.hutils.flask import hurl_for
        return hurl_for('openapi.docs')
    except Exception:
        return ''


def page_data():
    """Everything the API page draws."""
    facts = api_facts()
    groups = api_groups()
    return {
        'ap_facts': facts,
        'ap_groups': groups,
        'ap_fields': field_groups(),
        'ap_faults': fault_rows(),
        'ap_total': sum(one['n'] for one in groups),
        'ap_mine': sum(1 for one in groups for row in one['rows'] if row['mine']),
        'ap_bot': bool(hconfig(ConfigEnum.telegram_bot_token)),
        'ap_docs': docs_url(),
    }
