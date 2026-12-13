// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
import { shipsFree } from "./shipping";

export const atThreshold = shipsFree(5000, 5000);
