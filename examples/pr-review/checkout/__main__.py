# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Pass the discount by name so the call matches the pricing function."""
from .pricing import total

if __name__ == "__main__":
    print(total(1000, discount=150))
