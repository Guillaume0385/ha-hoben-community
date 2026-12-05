"""Inert #258 push witness collector, shared by injected offline adapters.

No session factory, I/O, HA import, native clock, CLI or admission lives here.
Construction leaves recording disabled and the report NOT RUN. Only an adapter
can supply locally verified sequence/application witnesses and orchestrate the
session. This is not a live report or permission to connect.
"""

import math

from scripts.ha_push_nominal_proof import LIMITS, MAX_UPDATES, empty


class PushWitnessCollector:
    """Passive synchronous taps; delegate delivery even if observation breaks.

    current_sequence reads the existing local client receipt sequence.
    application_matches checks actual owner/data identities after publication;
    it must return a bool. Payload references exist only during one callback,
    never in the closed report. The adapter owns initial/final/cleanup evidence.
    """

    def __init__(self, *, clock, current_sequence, application_matches):
        if not all(callable(f) for f in (clock, current_sequence, application_matches)):
            raise ValueError("injected witness functions required")
        self.clock = clock
        self.current_sequence = current_sequence
        self.application_matches = application_matches
        self.report, self.faults = empty(), set()
        self.anchor = self.last = self.pending = None
        self.collecting = False

    def stamp(self):
        value = self.clock()
        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or (self.last is not None and value < self.last)
        ):
            self.faults.add("clock")
            raise ValueError("invalid synthetic clock")
        self.last = value
        return value

    def prepare_receipt(self, generation, item):
        """Prepare metadata only; a broken tap must still delegate delivery."""
        if not self.collecting:
            return None
        if self.anchor is None:
            self.faults.add("initial")
            return None
        sequence, raw, state, _tick, _instant = item
        updates = self.report["updates"]
        if type(sequence) is int and sequence <= len(updates):
            return None  # A replay is not another receipt.
        if (
            type(sequence) is not int
            or sequence != len(updates) + 1
            or sequence > MAX_UPDATES
        ):
            self.faults.add("witness")
            return None
        elapsed = int((self.stamp() - self.anchor) * 1000)
        if elapsed >= LIMITS["observation_ms"]:
            return None
        row = dict(
            generation=generation, sequence=sequence, at_ms=elapsed, applied=False
        )
        return row, raw, state

    def receive(self, original, generation, item):
        """Observe a valid owner callback; never replace parsing or delivery."""
        try:
            pending = self.prepare_receipt(generation, item)
        except Exception:
            self.faults.add("witness")
            pending = None
        if pending is None:
            return original(generation, item)
        self.pending = pending
        try:
            result = original(generation, item)
            try:
                row, _raw, _state = pending
                current = self.current_sequence()
                if type(current) is not int or current != row["sequence"]:
                    self.faults.add("witness")
                self.report["updates"].append(row)
                if not row["applied"]:
                    self.faults.add("application")
            except Exception:
                self.faults.add("witness")
            return result
        finally:
            self.pending = None

    def publish(self, original, data):
        result = original(data)
        try:
            if self.pending is not None:
                row, raw, state = self.pending
                applied = self.application_matches(data, raw, state, row["generation"])
                if type(applied) is not bool:
                    raise ValueError("invalid application witness")
                row["applied"] = applied
        except Exception:
            self.faults.add("witness")
        return result
