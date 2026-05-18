"""Coordinator that subscribes to source sensors and computes derived state.

A `HydrothermiqueCoordinator` owns one (temperature, humidity) pair (i.e. one
room). It listens for state changes on either source entity, recomputes the
derived quantities, and signals listeners (the sensor/binary_sensor entities)
to refresh.

Sustained-window logic lives here: we keep a small rolling history of whether
a risk condition was met and only trip the corresponding flag after the
configured duration. This matches the "humidity bloom" criterion from EPA
mould guidance (>60% RH for >72 h to initiate growth) — we use a shorter,
more pragmatic threshold so the alert is useful at household timescales.
"""

from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from .classifier import ZoneInputs, classify_zone
from .const import (
    CONF_HUMIDITY_ENTITY,
    CONF_ROOM_NAME,
    CONF_TEMPERATURE_ENTITY,
    RH_MITE_MIN,
    RH_MOLD_MIN,
    T_MITE_MAX,
    T_MITE_MIN,
    ZONE_UNKNOWN,
)
from .psychrometrics import absolute_humidity_g_per_kg, dew_point_c

_LOGGER = logging.getLogger(__name__)

# Sustained window for risk flags. Short enough to be useful, long enough to
# filter brief excursions (e.g. a hot shower).
SUSTAINED_WINDOW: Final = timedelta(minutes=30)


@dataclass
class HydrothermiqueState:
    temperature_c: float | None
    relative_humidity_pct: float | None
    absolute_humidity_g_kg: float | None
    dew_point_c: float | None
    zone: str
    mold_risk_sustained: bool
    dust_mite_risk_sustained: bool
    last_updated: datetime


class HydrothermiqueCoordinator:
    """Owns the derived state for a single configured room."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.room_name: str = entry.data[CONF_ROOM_NAME]
        self.temperature_entity: str = entry.data[CONF_TEMPERATURE_ENTITY]
        self.humidity_entity: str = entry.data[CONF_HUMIDITY_ENTITY]

        self._listeners: list[CALLBACK_TYPE] = []
        self._unsub_state: CALLBACK_TYPE | None = None
        self._high_rh_history: deque[tuple[datetime, bool]] = deque()
        self._mite_history: deque[tuple[datetime, bool]] = deque()

        self.state: HydrothermiqueState = HydrothermiqueState(
            temperature_c=None,
            relative_humidity_pct=None,
            absolute_humidity_g_kg=None,
            dew_point_c=None,
            zone=ZONE_UNKNOWN,
            mold_risk_sustained=False,
            dust_mite_risk_sustained=False,
            last_updated=dt_util.utcnow(),
        )

    # --- lifecycle -----------------------------------------------------------

    async def async_start(self) -> None:
        self._unsub_state = async_track_state_change_event(
            self.hass,
            [self.temperature_entity, self.humidity_entity],
            self._handle_state_change,
        )
        # Prime with whatever the source entities already report.
        self._recompute()

    @callback
    def async_shutdown(self) -> None:
        if self._unsub_state is not None:
            self._unsub_state()
            self._unsub_state = None

    # --- listener plumbing ---------------------------------------------------

    @callback
    def async_add_listener(self, update_callback: CALLBACK_TYPE) -> CALLBACK_TYPE:
        self._listeners.append(update_callback)

        @callback
        def remove() -> None:
            if update_callback in self._listeners:
                self._listeners.remove(update_callback)

        return remove

    @callback
    def _notify(self) -> None:
        for cb in list(self._listeners):
            cb()

    # --- state handling ------------------------------------------------------

    @callback
    def _handle_state_change(self, _event: Event[EventStateChangedData]) -> None:
        self._recompute()

    def _read_float(self, entity_id: str) -> float | None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state in (None, "unknown", "unavailable", ""):
            return None
        try:
            return float(state.state)
        except (TypeError, ValueError):
            return None

    @callback
    def _recompute(self) -> None:
        now = dt_util.utcnow()
        t = self._read_float(self.temperature_entity)
        rh = self._read_float(self.humidity_entity)

        if t is None or rh is None:
            self.state = HydrothermiqueState(
                temperature_c=t,
                relative_humidity_pct=rh,
                absolute_humidity_g_kg=None,
                dew_point_c=None,
                zone=ZONE_UNKNOWN,
                mold_risk_sustained=False,
                dust_mite_risk_sustained=False,
                last_updated=now,
            )
            self._notify()
            return

        ah = absolute_humidity_g_per_kg(t, rh)
        dp = dew_point_c(t, rh)

        high_rh_now = rh > RH_MOLD_MIN
        mite_now = rh > RH_MITE_MIN and T_MITE_MIN <= t <= T_MITE_MAX

        mold_sustained = self._update_history(self._high_rh_history, high_rh_now, now)
        mite_sustained = self._update_history(self._mite_history, mite_now, now)

        zone = classify_zone(
            ZoneInputs(
                temperature_c=t,
                relative_humidity_pct=rh,
                high_rh_sustained=mold_sustained if high_rh_now else None,
                mite_conditions_sustained=mite_sustained if mite_now else None,
            )
        )

        self.state = HydrothermiqueState(
            temperature_c=t,
            relative_humidity_pct=rh,
            absolute_humidity_g_kg=ah,
            dew_point_c=dp,
            zone=zone,
            mold_risk_sustained=mold_sustained,
            dust_mite_risk_sustained=mite_sustained,
            last_updated=now,
        )
        self._notify()

    @staticmethod
    def _update_history(
        history: deque[tuple[datetime, bool]],
        current: bool,
        now: datetime,
    ) -> bool:
        """Append the current reading and return True iff condition held for
        the entire window.
        """
        history.append((now, current))
        cutoff = now - SUSTAINED_WINDOW
        while history and history[0][0] < cutoff:
            history.popleft()
        if not history:
            return False
        # Sustained = condition was true for the full window AND the window
        # actually spans the required duration.
        spans_window = (now - history[0][0]) >= SUSTAINED_WINDOW
        return spans_window and all(value for _, value in history)
