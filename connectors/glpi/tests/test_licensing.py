"""Licence signée, vérifiée hors ligne (glpi_connector.licensing)."""
import base64
import json
from datetime import date, timedelta

import pytest

from glpi_connector import licensing, runtime_config


def test_valid_licence_is_accepted(issue_licence):
    lic = licensing.verify_licence(issue_licence(days=365, client="ACME SAS"))
    assert lic.client == "ACME SAS" and lic.formule == "on-premise" and lic.state() == "valid"


def _tamper(text, **changes):
    header, line = text.strip().splitlines()
    body, sig = line.split(".")
    data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    data.update(changes)
    new_body = base64.urlsafe_b64encode(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).decode().rstrip("=")
    return f"{header}\n{new_body}.{sig}\n"


@pytest.mark.parametrize("changes", [{"expires_on": "2099-12-31"}, {"formule": "hebergee"}, {"client": "Pirate"}])
def test_any_modification_breaks_the_signature(issue_licence, changes):
    with pytest.raises(licensing.LicenceError, match="Signature invalide"):
        licensing.verify_licence(_tamper(issue_licence(), **changes))


def test_licence_signed_by_another_key_is_refused():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from glpi_connector.licence_admin import build_payload
    foreign = licensing.sign_licence(
        build_payload(client="X", email="x@x", formule="on-premise", expires_on=date.today() + timedelta(days=9)),
        Ed25519PrivateKey.generate(),
    )
    with pytest.raises(licensing.LicenceError, match="Signature invalide"):
        licensing.verify_licence(foreign)


@pytest.mark.parametrize("text", ["", "n'importe quoi", "TIQIA-LICENCE-1\nabc", "TIQIA-LICENCE-1\n!!!.???"])
def test_garbage_is_refused(text):
    with pytest.raises(licensing.LicenceError):
        licensing.verify_licence(text)


def test_expiry_grace_then_stop(issue_licence):
    lic = licensing.verify_licence(issue_licence(days=10))
    assert lic.state(lic.expires_on) == "valid"
    assert lic.state(lic.expires_on + timedelta(days=1)) == "grace" and lic.usable(lic.expires_on + timedelta(days=1))
    end = lic.expires_on + timedelta(days=licensing.GRACE_DAYS + 1)
    assert lic.state(end) == "expired" and not lic.usable(end)


def test_licence_problem_reflects_configuration(issue_licence):
    assert "Aucune licence" in licensing.licence_problem()
    runtime_config.update(licence=issue_licence(days=-(licensing.GRACE_DAYS + 2)))
    assert "expirée" in licensing.licence_problem()
    runtime_config.update(licence=issue_licence(days=30))
    assert licensing.licence_problem() is None


def test_production_public_key_is_a_real_ed25519_key():
    # Garde-fou : la clé embarquée dans le logiciel livré doit être une vraie clé (32 octets).
    import re
    from pathlib import Path
    source = Path(licensing.__file__).read_text(encoding="utf-8")
    key = re.search(r'^PUBLIC_KEY_B64 = "([^"]+)"', source, re.M).group(1)
    assert len(base64.b64decode(key)) == 32
