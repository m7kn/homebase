"""Explicitly imported view registry for homebase (Nuitka-safe)."""

from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.views.compute import ComputeView
from homebase.ui.views.devices import DevicesView
from homebase.ui.views.environment import EnvironmentView
from homebase.ui.views.network import NetworkView
from homebase.ui.views.overview import OverviewView
from homebase.ui.views.places import PlacesView
from homebase.ui.views.services import ServicesView
from homebase.ui.views.settings import SettingsView
from homebase.ui.views.storage import StorageView
from homebase.ui.views.sysconfig import ConfigView

__all__ = [
    "BaseView",
    "ComputeView",
    "ConfigView",
    "DevicesView",
    "EnvironmentView",
    "NetworkView",
    "OverviewView",
    "PlacesView",
    "ServicesView",
    "SettingsView",
    "StorageView",
    "ViewCallbacks",
]
