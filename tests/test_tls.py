"""The app trusts Let's Encrypt's own roots (archipelago.gg), with verification still on."""
import hashlib
import ssl

from app import tls

def _ders():
    parts = tls.LETS_ENCRYPT_ROOTS.split("-----END CERTIFICATE-----")
    return [ssl.PEM_cert_to_DER_cert(p.strip() + "\n-----END CERTIFICATE-----\n") for p in parts if "BEGIN" in p]


def test_roots_are_the_published_ones():
    got = {hashlib.sha256(d).hexdigest() for d in _ders()}
    assert len(got) == 4
    assert {"96bcec06264976f37460779acf28c5a7cfe8a3c0aae11a8ffcee05c0bddf08c6",
            "69729b8e15a86efc177a57afb7171dfc64add28c2fca8cf1507e34453ccb1470",
            "e57b7e6f150c419102e8d5c055729ff967b9d1a829bf00cec89ca604ebf4a86f",
            "e14ffcad5b0025731006caa43a121a22d8e9700f4fb9cf852f02a708aa5d5666"} == got


def test_context_verifies():
    ctx = tls.context()
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname
    assert ctx.cert_store_stats()["x509_ca"] >= 4
