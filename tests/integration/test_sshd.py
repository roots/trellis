from tests.integration.conftest import run_cmd


def sshd_options() -> dict[str, str]:
    result = run_cmd("sudo", "/usr/sbin/sshd", "-T")
    return dict(line.split(" ", 1) for line in result.stdout.splitlines() if " " in line)


def test_post_quantum_key_exchange():
    assert "mlkem768x25519-sha256" in sshd_options()["kexalgorithms"].split(",")


def test_weak_algorithms_removed():
    options = sshd_options()

    assert "ecdh-sha2" not in options["kexalgorithms"]
    assert "sha1" not in options["macs"]
    assert "ecdsa" not in options["hostkeyalgorithms"]
