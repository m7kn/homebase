"""Explicitly imported view registry for homebase (Nuitka-safe)."""

from homebase.ui.views.base import BaseView, ViewCallbacks
from homebase.ui.views.hardware import HardwareView
from homebase.ui.views.network import NetworkView
from homebase.ui.views.overview import OverviewView
from homebase.ui.views.places import PlacesView
from homebase.ui.views.storage import StorageView
from homebase.ui.views.system import SystemView

__all__ = [
    "BaseView",
    "HardwareView",
    "NetworkView",
    "OverviewView",
    "PlacesView",
    "StorageView",
    "SystemView",
    "ViewCallbacks",
]
