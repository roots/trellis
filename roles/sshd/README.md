The `sshd` role creates the following two configuration files on the server, setting secure defaults.

* SSH server: `/etc/ssh/sshd_config`
* SSH client: `/etc/ssh/ssh_config`

## Open a backup SSH connection

When you modify SSH settings, you risk creating a configuration that blocks your future access. As a precaution, open a backup SSH connection in a second terminal before running the `sshd` role. Use this backup connection to resolve any configuration problems you encounter. Keep the connection active until you are confident your revised SSH configuration will allow you future access.

```
ssh -o ServerAliveInterval=60 root@12.34.56.78
```

The `ServerAliveInterval` option causes your SSH client to periodically send the server messages that the connection is still alive. This helps prevent the server or your NAT router from pruning the connection as stale. If you are using PuTTY or WinSCP, change the "Seconds between keepalives" to 60.

## Full configuration

To keep the files as simple as possible, options are omitted if their system defaults are secure and broadly applicable. You may see the full and active configuration by running the following commands on your server.

* SSH server (`sshd_config`): `sshd -T`
* SSH client (`ssh_config`): `ssh -G example.com`

There are [resources](#resources) for understanding each option.

## Customize via variables

Options are defined as a map of OpenSSH option names to values. The defaults are `sshd_options_default` and `ssh_options_default` in `defaults/main.yml`. To change or add options, define `sshd_options_custom` (server) or `ssh_options_custom` (client) in a file such as `group_vars/all/security.yml`. Any option in [sshd_config](https://man.openbsd.org/sshd_config) or [ssh_config](https://man.openbsd.org/ssh_config) can be used.

```
# group_vars/all/security.yml

sshd_options_custom:
  ClientAliveInterval: 300
  X11Forwarding: true
  AcceptEnv:
    - LANG
    - LC_*
  PrintMotd: []
```

* Option names must match the case of the defaults to replace them (e.g., `MACs`).
* `true` and `false` become `yes` and `no`.
* A list adds a line for each item, for options that can be repeated (e.g., `AcceptEnv`, `HostKey`, `ListenAddress`, `Port`).
* An empty list omits a default option.

Use `sshd_permit_root_login` and `sshd_password_authentication` to set `PermitRootLogin` and `PasswordAuthentication`, because Trellis uses them outside of this role.

The server and client options are independent. To change both, set the option in both variables.

### Algorithms

By default, weak algorithms are removed from OpenSSH's defaults with `-`, which may include `*` and `?` wildcards. To add algorithms to OpenSSH's defaults instead, use `+`. To use a fixed list, omit the prefix.

A prefix applies to the whole list, so `+` can't be combined with the Trellis defaults' `-`. To allow an algorithm that Trellis removes, leave it out of your own `-` list.

```
# group_vars/all/security.yml

sshd_options_custom:
  # Allow hmac-sha1 (less secure)
  MACs: -umac-64*,umac-128@openssh.com

  # Allow CBC mode ciphers (less secure)
  Ciphers: +aes256-cbc,aes192-cbc,aes128-cbc

  # Accommodate older systems by adding weaker kex algorithms to OpenSSH's defaults (less secure)
  KexAlgorithms: +diffie-hellman-group14-sha1
```

### Host keys

The server uses OpenSSH's default host keys, except ECDSA. With OpenSSH 10.6 or newer, that includes a hybrid post-quantum `ssh-mldsa44-ed25519` key, which Trellis generates if it doesn't exist.

## Customize via child templates

If you can't [customize via variables](#customize-via-variables) (e.g., to add a `Match` block), first check the [full configuration](#full-configuration) to verify that the default in effect is not what you want. If you need to make a change, you may create a child template to override the default template.

Create your child templates following the [Jinja template inheritance](http://jinja.pocoo.org/docs/latest/templates/#template-inheritance) docs and the guidelines below.


### Designate a child template

Use the `sshd_config` and `ssh_config` variables to inform Trellis of the child templates you have created. Below is an example of designating child templates in a new `templates` directory in your Trellis project root (e.g., next to the `server.yml` playbook).

```
# group_vars/all/main.yml

sshd_config: "{{ playbook_dir }}/templates/sshd_config.j2"
ssh_config: "{{ playbook_dir }}/templates/ssh_config.j2"
```

### Create a child template

Create your child templates at the paths you designated in the `sshd_config` and `ssh_config` variables described above. [Child templates](http://jinja.pocoo.org/docs/latest/templates/#child-template) must include two elements:

* an `{% extends 'base_template' %}` statement
* one or more `{% block block_name %}` blocks

The path for your base template – referenced in your `extends` statement – must be relative to the `server.yml` playbook (i.e., relative to the Trellis root directory). See the examples below.

Here is an example child template that adds some sftp settings to the end of the `sshd_config`.

```
# templates/sshd_config.j2

{% extends 'roles/sshd/templates/sshd_config.j2' %}

{% block main %}
{{ super() }}
Match Group sftponly
AllowAgentForwarding no
ChrootDirectory /home/%u
ForceCommand internal-sftp
PermitRootLogin no
{%- endblock %}
```
The [`{{ super() }}`](http://jinja.pocoo.org/docs/latest/templates/#super-blocks) Jinja2 function returns the original block content from the base template, and can be omitted if you don't want to include the original content.

Here is an example child template that adds host-specific SSH options at the beginning of `ssh_config`.

```
# templates/ssh_config.j2

{% extends 'roles/sshd/templates/ssh_config.j2' %}

{% block main %}
# Host-specific configuration
Host example.com example2.com
	Port 2222
	ForwardAgent yes

# Global defaults for all Hosts
{{ super() }}
{%- endblock %}
```

## Troubleshooting

See the Trellis docs for [troubleshooting SSH connections](https://roots.io/trellis/docs/troubleshooting/#ssh-connections).

## Resources

* Ubuntu manpage for [sshd_config](http://manpages.ubuntu.com/manpages/xenial/en/man5/sshd_config.5.html)
* Ubuntu manpage for [ssh_config](http://manpages.ubuntu.com/manpages/xenial/en/man5/ssh_config.5.html)
* stribika's [Secure Secure Shell](https://stribika.github.io/2015/01/04/secure-secure-shell.html) post
* MozillaWiki's [security guidelines for OpenSSH](https://wiki.mozilla.org/Security/Guidelines/OpenSSH)
* bettercrypto.org's [Applied Crypto Hardening](https://bettercrypto.org/static/applied-crypto-hardening.pdf)

## Attribution

Many thanks to [nickjj](https://github.com/nickjj/) for creating the [original version](https://github.com/nickjj/ansible-sshd/) of this role.
