interface Entry<V> {
  value: V;
  expiresAt: number;
}

export class TtlCache<K, V> {
  private readonly entries = new Map<K, Entry<V>>();

  constructor(private readonly defaultTtlMs: number) {
    if (!Number.isFinite(defaultTtlMs) || defaultTtlMs < 0) {
      throw new RangeError("defaultTtlMs must be a non-negative finite number");
    }
  }

  set(key: K, value: V, ttlMs: number = this.defaultTtlMs): this {
    if (!Number.isFinite(ttlMs) || ttlMs < 0) {
      throw new RangeError("ttlMs must be a non-negative finite number");
    }
    this.entries.set(key, { value, expiresAt: Date.now() + ttlMs });
    return this;
  }

  get(key: K): V | undefined {
    return this.liveEntry(key)?.value;
  }

  has(key: K): boolean {
    return this.liveEntry(key) !== undefined;
  }

  delete(key: K): boolean {
    return this.entries.delete(key);
  }

  clear(): void {
    this.entries.clear();
  }

  /** Number of entries that have not expired. */
  get size(): number {
    this.prune();
    return this.entries.size;
  }

  /** Removes every expired entry. */
  prune(): void {
    const now = Date.now();
    for (const [key, entry] of this.entries) {
      if (now >= entry.expiresAt) {
        this.entries.delete(key);
      }
    }
  }

  private liveEntry(key: K): Entry<V> | undefined {
    const entry = this.entries.get(key);
    if (entry === undefined) {
      return undefined;
    }
    if (Date.now() >= entry.expiresAt) {
      this.entries.delete(key);
      return undefined;
    }
    return entry;
  }
}
