from tests.templates.render import render_template


def test_cache_use_stale_excludes_updating_by_default() -> None:
    rendered = render_template("roles/nginx/templates/nginx.conf.j2")

    assert "fastcgi_cache_use_stale error timeout invalid_header http_500;" in rendered
    assert "fastcgi_cache_use_stale updating error timeout invalid_header http_500;" not in rendered


def test_cache_use_stale_includes_updating_when_enabled() -> None:
    rendered = render_template(
        "roles/nginx/templates/nginx.conf.j2",
        overrides={"nginx_cache_use_stale": "updating error timeout invalid_header http_500"},
    )

    assert "fastcgi_cache_use_stale updating error timeout invalid_header http_500;" in rendered


def test_cloudflare_real_ip_is_disabled_by_default() -> None:
    rendered = render_template("roles/nginx/templates/nginx.conf.j2")

    assert "real_ip" not in rendered


def test_cloudflare_real_ip_trusts_fetched_ranges_when_enabled() -> None:
    rendered = render_template(
        "roles/nginx/templates/nginx.conf.j2",
        overrides={
            "nginx_cloudflare_real_ip": True,
            "nginx_cloudflare_ips": {
                "json": {"result": {"ipv4_cidrs": ["192.0.2.0/24"], "ipv6_cidrs": ["2001:db8::/32"]}},
            },
        },
    )

    assert "real_ip_header CF-Connecting-IP;" in rendered
    assert "set_real_ip_from 192.0.2.0/24;" in rendered
    assert "set_real_ip_from 2001:db8::/32;" in rendered
