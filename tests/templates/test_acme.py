from tests.templates.render import render_template

LETSENCRYPT_SITE = {
    "site_hosts": ["example.com", "www.example.com"],
    "is_first_site_use_ssl": True,
    "omit": "__omit_place_holder__",
    "item": {"value": {"ssl": {"enabled": True, "provider": "letsencrypt"}}},
}


def test_acme_issuer_absent_without_letsencrypt_sites() -> None:
    rendered = render_template("roles/nginx/templates/nginx.conf.j2")

    assert "acme_issuer" not in rendered
    assert "acme_shared_zone" not in rendered


def test_acme_issuer_uses_p384_account_key() -> None:
    rendered = render_template(
        "roles/nginx/templates/nginx.conf.j2",
        overrides={"sites_using_letsencrypt": ["example.com"]},
    )

    assert "acme_issuer letsencrypt {" in rendered
    assert "uri             https://acme-v02.api.letsencrypt.org/directory;" in rendered
    assert "account_key     ecdsa:384;" in rendered
    assert "acme_shared_zone zone=acme:1M;" in rendered


def test_letsencrypt_site_requests_p384_certificate_for_all_hosts() -> None:
    rendered = render_template(
        "roles/wordpress-setup/templates/wordpress-site.conf.j2",
        overrides=LETSENCRYPT_SITE,
    )

    assert "acme_certificate letsencrypt example.com www.example.com key=ecdsa:384;" in rendered
    assert "ssl_certificate         $acme_certificate;" in rendered
    assert "ssl_certificate_key     $acme_certificate_key;" in rendered
    assert "acme-challenge-location.conf" not in rendered
