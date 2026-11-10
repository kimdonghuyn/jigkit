export type Product = { id: string; name: string; blurb: string; priceCents: number; stock: number };

const products: Product[] = [
  { id: "mug", name: "Stoneware mug", blurb: "A 350 ml wheel-thrown stoneware mug with a matte blue glaze, safe for the dishwasher.", priceCents: 1800, stock: 12 },
  { id: "notebook", name: "Dot-grid notebook", blurb: "An A5 notebook with 160 pages of 100 gsm dot-grid paper that lies flat when open.", priceCents: 1250, stock: 40 },
  { id: "tote", name: "Canvas tote", blurb: "A heavy cotton canvas tote with an inside pocket, sized for a laptop and groceries.", priceCents: 2400, stock: 3 },
];

export function listProducts(): Product[] {
  return products;
}

export function findProduct(id: string): Product | undefined {
  return products.find((p) => p.id === id);
}
