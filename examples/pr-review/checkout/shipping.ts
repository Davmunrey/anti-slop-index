// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// Free shipping starts at the threshold, including the last cent.
export const shipsFree = (totalCents: number, thresholdCents: number): boolean =>
  totalCents >= thresholdCents;
