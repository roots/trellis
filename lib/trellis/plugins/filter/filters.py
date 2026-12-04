import re
import types

from ansible import errors
from jinja2 import pass_environment

def to_env(dict_value):
    envs = ['{0}="{1}"'.format(key.upper(), str(value).replace('"', '\\"')) for key, value in sorted(dict_value.items())]
    return "\n".join(envs)

def underscore(value):
    ''' Convert dots to underscore in a string '''
    return value.replace('.', '_')

def get_nested_attr(data, attr_path):
    """Helper to safely get a nested attribute from a dict."""
    keys = attr_path.split('.')
    for key in keys:
        if not isinstance(data, dict) or key not in data:
            return None
        data = data[key]
    return data

@pass_environment
def select_sites(env, sites, attr_path, test_name='defined', *args):
    """
    A filter that mimics selectattr but works on nested attributes safely.
    It uses Jinja's own built-in tests.
    """
    test_func = env.tests.get(test_name)
    if test_func is None:
        raise Exception(f"Unknown Jinja2 test '{test_name}'")

    if not isinstance(sites, dict):
        return {}

    result = {}
    for name, site_data in sites.items():
        value_to_test = get_nested_attr(site_data, attr_path)

        # For most tests, we skip sites where the attribute doesn't exist.
        if value_to_test is None and test_name != 'defined':
            continue

        # Handle tests that don't take arguments, like 'true' or 'false'
        if not args and test_name in ['true', 'false', 'undefined', 'defined']:
             if test_func(value_to_test):
                result[name] = site_data
        # Handle tests that do take arguments
        elif test_func(value_to_test, *args):
            result[name] = site_data

    return result

URL_PATTERN = re.compile(r'^https?://')

AUTHORIZED_KEYS_TOKEN_PATTERN = re.compile(r'(?:[^\s"]|"(?:\\.|[^"\\])*"?)+')
KEY_TYPE_PATTERN = re.compile(r'^(?:(?:webauthn-)?sk-)?(?:ssh|ecdsa|rsa)-[A-Za-z0-9@.-]+$')

def parse_authorized_key(line):
    ''' The key type and key of an authorized_keys line, with or without options '''
    tokens = AUTHORIZED_KEYS_TOKEN_PATTERN.findall(line)
    for index, token in enumerate(tokens):
        if KEY_TYPE_PATTERN.match(token):
            return token, tokens[index + 1] if index + 1 < len(tokens) else ''
    return '', ''

def ssh_authorized_keys(users, fetched=None, extra=None):
    """
    Expand each user's `keys` into one entry per authorized_keys line.

    URL sources are replaced with their content from `fetched`, the results of a
    `uri` loop. `extra` maps user names to additional key sources.
    """
    contents = {result['item']: result.get('content', '') for result in (fetched or []) if 'item' in result}
    groups = {user['name']: (user.get('groups') or [None])[0] for user in users or []}
    sources = [(user['name'], source) for user in users or [] for source in user.get('keys') or []]
    sources += [(name, source) for name, user_sources in (extra or {}).items() for source in user_sources or []]

    keys = []
    seen = set()
    for name, source in sources:
        if not source:
            continue
        if URL_PATTERN.match(source):
            if source not in contents:
                raise errors.AnsibleFilterError("SSH keys for '{0}' weren't fetched from {1}".format(name, source))
            source = contents[source]
        for line in source.splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            key_type, key = parse_authorized_key(line)
            identity = (name, key) if key else (name, line)
            if identity in seen:
                continue
            seen.add(identity)
            keys.append({
                'user': name,
                'group': groups.get(name),
                'key': line,
                'mldsa': key_type.startswith('ssh-mldsa'),
            })
    return keys

class FilterModule(object):
    def filters(self):
        return {
            'select_sites': select_sites,
            'ssh_authorized_keys': ssh_authorized_keys,
            'to_env': to_env,
            'underscore': underscore,
        }
