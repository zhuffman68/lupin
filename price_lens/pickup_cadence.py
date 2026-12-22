"""Activity-driven scheduling for training crops, independent of price capture."""

QUIET, ACTIVE, BURST = 15, 30, 60
RATES = (QUIET, ACTIVE, BURST)


class PickupCadence:
    """Use decoded changes, never background motion, to request more samples."""

    def __init__(self):
        self.rate = QUIET
        self.active_until = self.burst_until = self.slow_until = 0.
        self.last_at = self.last_change = None
        self.tail = None
        self.contrast = 0
        self.recovered = 0

    def observe(self, payload, at, *, backlog=0, age_ms=0):
        if self.last_at is not None and at <= self.last_at:
            return self.rate
        self.last_at = at
        if backlog >= 2 or age_ms >= 120:
            self.slow_until = at + .6
            self.recovered = 0
        elif self.slow_until > at:
            self.recovered = self.recovered + 1 if not backlog and age_ms < 40 else 0
            if self.recovered >= 2:
                self.slow_until = at
        rows = payload.get('lines') if isinstance(payload,dict) and payload.get('valid') is True else None
        if isinstance(rows,list) and rows:
            bottom = rows[-1]
            if isinstance(bottom,dict) and bottom.get('kind') in ('exp','party_exp','item','meso'):
                # Changes near the top of the log often mean old letters
                # fading. Only count changes at the foot for scheduling.
                contrast = bottom.get('inkContrast')
                contrast = contrast if type(contrast) is int else 0
                key = bottom.get('key')
                changed = key != self.tail or contrast >= self.contrast + 35
                self.tail, self.contrast = key, contrast
                if changed:
                    self.active_until = at + 2.5
                    if bottom.get('kind') in ('meso','item') or (
                            self.last_change is not None and at-self.last_change < .35):
                        self.burst_until = at + .8
                    self.last_change = at
        elif rows == [] and payload.get('state') == 'empty' and not payload.get('partial'):
            self.tail, self.contrast = None, 0
        if at < self.slow_until:
            self.rate = QUIET
        elif at < self.burst_until:
            self.rate = BURST
        elif at < self.active_until:
            self.rate = ACTIVE
        else:
            self.rate = QUIET
        return self.rate


def extra_due(rate, elapsed, since_extra):
    """A quiet stream takes one extra every other full frame."""
    if rate == QUIET:
        return .038 <= elapsed < .075 and since_extra >= .155
    # Bound the number of intermediate slots even when the compositor
    # supplies e.g. 144 fps. Allow mild jitter, never duplicate a slot.
    slot = int(elapsed * rate + .17)
    previous = int((elapsed - since_extra) * rate + .17)
    return (0 < slot < rate // 10 and previous < slot and elapsed < .09
            and since_extra * rate >= .83)
