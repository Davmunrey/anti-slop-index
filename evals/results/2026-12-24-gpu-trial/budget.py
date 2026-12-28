# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep the GPU trial under its spending limit. Standard library only, so CI tests it without a Modal account.

Before each call the ledger books the most that the call can cost. When the call ends, it replaces that amount with
the time the call took. A run that dies halfway leaves the whole amount booked, so the ledger can only overstate.
"""
import hashlib
from datetime import datetime, timezone

# Modal drops a stored entry after seven days without use, and an empty ledger would allow the money again.
# Nothing can be booked before 24 December 2026, so the trial closes before the first entry can expire.
END = datetime(2026, 12, 30, tzinfo=timezone.utc)
# US dollars over every run. The owner approved 20 on 24 December, 8 more on 28 December 2026 and, later that day, up to
# 7 more for the frozen set. 21.68 were booked by then.
LIMIT = 28.6

# List prices per second from https://modal.com/pricing, read on 24 December 2026.
CORE = 0.0000131
GIB = 0.00000222
GPUS = {  # Name in Modal: price per second and memory in GB.
    "A10": (0.000275, 24),
    "L40S": (0.000553, 48),
    "A100-80GB": (0.000747, 80),
}
# Reserved cores and GiB. The upper bound stops a container that asks for more, and the ledger charges that bound.
CPU = (4, 8)
MEMORY = (16, 64)

# Tag in the Ollama library: the smallest GPU memory that holds the weights and a 16k context, in GB.
# Each of these models is published under Apache 2.0.
MODELS = {
    "qwen3:14b": 24,  # The model of the free review today, 9 GB.
    "qwen3.8:27b": 48,  # 19 GB. It may fit 24 GB, but a layer left on the CPU would spoil the timing.
    "qwen4:35b-a3b": 48,  # 37 GB, a mixture of experts with 3B active parameters.
    "qwen3-coder-next:q4_K_M": 80,  # 52 GB, a mixture of experts with 3B active parameters.
}


# The one frozen set, and the only setup that may read it. The rules were fixed before the run.
FROZEN = "introduced-frozen"
FINAL = {"action": "sample", "model": "qwen3.8:27b", "think": True, "samples": 1}


def allow(chosen, **setup):
    """Refuse the frozen set to every setup but the final one, so that nobody tunes on it."""
    if chosen == FROZEN and setup != FINAL:
        raise ValueError(f"{FROZEN} is scored once, with the final setup only: {FINAL}.")


def draw(groups, seed="gpu-trial-2026-12-24"):
    """Shuffle each group by a hash, which gives the same order every time, and take one from each group in turn.

    A run that stops when the money ends has then read about as many cases of each language, and nobody picked them.
    """
    def place(member):
        return hashlib.sha256(f"{seed}:{member}".encode()).hexdigest()

    left = [sorted(groups[name], key=place) for name in sorted(groups)]
    order = []
    while any(left):
        order += [members.pop() for members in left if members]
    return order


class OverBudget(Exception):
    """The next call could pass the limit, so nothing was started."""


def rate(gpu=None):
    """Return the highest price per second of one container."""
    return (GPUS[gpu][0] if gpu else 0) + CPU[1] * CORE + MEMORY[1] * GIB


def pick(model, gpu):
    """Refuse a model that is not on the list or does not fit the GPU."""
    if model not in MODELS:
        raise ValueError(f"Use one of: {', '.join(MODELS)}.")
    if gpu not in GPUS:
        raise ValueError(f"Use one of: {', '.join(GPUS)}.")
    if GPUS[gpu][1] < MODELS[model]:
        raise ValueError(f"{model} needs a GPU with {MODELS[model]} GB. {gpu} has {GPUS[gpu][1]} GB.")


class Ledger:
    """Record spending in a mapping that outlives the run, such as a modal.Dict."""

    def __init__(self, store, limit=LIMIT, now=None):
        self.store, self.limit = store, limit
        self.now = now or (lambda: datetime.now(timezone.utc))

    @property
    def spent(self):
        return float(self.store.get("spent", 0.0))

    def book(self, amount):
        """Book an amount before spending it, or refuse."""
        if amount < 0:
            raise ValueError("Book a positive amount.")
        if self.now() >= END:
            raise OverBudget("The trial is over. Its ledger can expire now, so nothing more may be spent.")
        total = self.spent + amount
        if total > self.limit:
            raise OverBudget(f"Stopped before spending. ${self.spent:.2f} is booked and this step could cost "
                             f"${amount:.2f}, which passes the limit of ${self.limit:.2f}.")
        self.store["spent"] = total

    def settle(self, booked, actual):
        """Replace a booked amount with what the call took. A call never settles above zero change by accident."""
        self.store["spent"] = max(0.0, self.spent - booked + max(0.0, actual))
