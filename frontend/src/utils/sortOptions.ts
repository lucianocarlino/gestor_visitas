/**
 * Alphabetical sorting helper for dropdown options (Spanish locale, numeric-aware).
 */

export function sortByLabel<T>(items: readonly T[], getLabel: (item: T) => string): T[] {
  return [...items].sort((a, b) =>
    getLabel(a).localeCompare(getLabel(b), 'es', { numeric: true, sensitivity: 'base' })
  );
}
