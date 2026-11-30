"""
Provider set-up. With no fanart.tv key, every fanart.tv request timed out,
so the provider is skipped.
"""
import pytest

from lidarrmetadata import api, provider


@pytest.fixture
def no_providers(monkeypatch):
    monkeypatch.setattr(provider.Provider, 'providers', [])


def _names():
    return [type(p).__name__.upper() for p in provider.Provider.providers]


def test_fanart_skipped_without_key(no_providers):
    api.setup_providers({'FANARTTVPROVIDER': ([''], {}), 'WIKIPEDIAPROVIDER': ([], {})})
    assert _names() == ['WIKIPEDIAPROVIDER']


def test_fanart_kept_with_key(no_providers):
    api.setup_providers({'FANARTTVPROVIDER': (['abc123'], {})})
    assert _names() == ['FANARTTVPROVIDER']
