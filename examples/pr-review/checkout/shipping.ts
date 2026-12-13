// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// At 5000 cents, cart.ts should report false, true and true for 4999, 5000 and 5001.
export const shipsFree = (totalCents: number, thresholdCents: number): boolean =>
  totalCents >= thresholdCents;
