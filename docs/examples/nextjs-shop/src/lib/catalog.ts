export type Product = { id: string; name: string; priceCents: number; stock: number };

const products: Product[] = [
  { id: "mug", name: "Stoneware mug", priceCents: 1800, stock: 12 },
  { id: "notebook", name: "Dot-grid notebook", priceCents: 1250, stock: 40 },
  { id: "tote", name: "Canvas tote", priceCents: 2400, stock: 3 },
];

export function listProducts(): Product[] {
  return products;
}

export function findProduct(id: string): Product | undefined {
  return products.find((p) => p.id === id);
}
