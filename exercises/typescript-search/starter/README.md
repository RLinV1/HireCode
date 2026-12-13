# Product catalog search

The storefront uses `searchCatalog` to filter products by name and category. The current matcher treats the query as a single phrase, which means shoppers miss products when they enter words in a different order or search across fields.

Update `matchesQuery` so every whitespace-separated term must match. A term matches if it appears as a case-insensitive substring of the product name or category. Terms may match in either field and in any order. For example, `outdoor lantern` matches a product named `Solar Lantern` in the `Outdoor Lighting` category. Ignore leading, trailing, and repeated whitespace, including tabs and line breaks.

An empty or whitespace-only query returns every product. Results keep the catalog's original order.

Use TypeScript 5.7 and Node 20 or later. Install dependencies with `npm install --ignore-scripts --no-audit --no-fund`, then run `npm test`. The starter compiles and intentionally fails tests for multi-term queries.
