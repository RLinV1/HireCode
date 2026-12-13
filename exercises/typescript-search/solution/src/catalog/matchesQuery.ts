export interface Product {
  id: string;
  name: string;
  category: string;
}

export function matchesQuery(product: Product, query: string): boolean {
  const terms = query.toLowerCase().split(/\s+/).filter(Boolean);
  const name = product.name.toLowerCase();
  const category = product.category.toLowerCase();

  return terms.every((term) => name.includes(term) || category.includes(term));
}
