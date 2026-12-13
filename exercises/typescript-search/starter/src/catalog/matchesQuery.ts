export interface Product {
  id: string;
  name: string;
  category: string;
}

export function matchesQuery(product: Product, query: string): boolean {
  const phrase = query.trim().toLowerCase();
  const name = product.name.toLowerCase();
  const category = product.category.toLowerCase();

  return name.includes(phrase) || category.includes(phrase);
}
