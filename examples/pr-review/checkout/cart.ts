// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
import { shipsFree } from "./shipping";

export const belowThreshold = shipsFree(4999, 5000);
export const atThreshold = shipsFree(5000, 5000);
export const aboveThreshold = shipsFree(5001, 5000);
