// A free account may export up to and including 100 contacts.
export const canExport = (rows: number, pro: boolean) => pro ? true : rows < 100;
