import pytest

from tests.templates.render import render_template


@pytest.mark.parametrize(
    ("template", "options_var", "indent"),
    [
        ("roles/sshd/templates/sshd_config.j2", "sshd_options", ""),
        ("roles/sshd/templates/ssh_config.j2", "ssh_options", "  "),
    ],
)
def test_options(template: str, options_var: str, indent: str) -> None:
    rendered = render_template(
        template,
        overrides={
            options_var: {
                "UsePAM": True,
                "PrintMotd": False,
                "LoginGraceTime": 30,
                "ClientAliveCountMax": 0,
                "MACs": "-*sha1*,umac-64*",
                "Port": [22, 2222],
                "AcceptEnv": [],
                "Banner": None,
            }
        },
    )

    options = [line for line in rendered.splitlines() if line and not line.startswith(("#", "Host *"))]
    assert options == [
        f"{indent}UsePAM yes",
        f"{indent}PrintMotd no",
        f"{indent}LoginGraceTime 30",
        f"{indent}ClientAliveCountMax 0",
        f"{indent}MACs -*sha1*,umac-64*",
        f"{indent}Port 22",
        f"{indent}Port 2222",
    ]
