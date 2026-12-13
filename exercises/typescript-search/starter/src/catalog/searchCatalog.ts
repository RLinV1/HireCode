import { matchesQuery, type Product } from "./matchesQuery";

export function searchCatalog(catalog: readonly Product[], query: string): Product[] {
  return catalog.filter((product) => matchesQuery(product, query));
}
