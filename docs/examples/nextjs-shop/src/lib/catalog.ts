export type Product = {
  id: string;
  name: string;
  blurb: string;
  priceCents: number;
  stock: number;
  /** Photo from Unsplash (free licence) and what it shows. */
  image: { src: string; alt: string };
};

const products: Product[] = [
  {
    id: "mug",
    name: "Stoneware mug",
    blurb: "A 350 ml wheel-thrown stoneware mug with a matte blue glaze, safe for the dishwasher.",
    priceCents: 1800,
    stock: 12,
    image: { src: "https://images.unsplash.com/photo-1766848482243-4379ac576b1d", alt: "Two unglazed stoneware mugs on linen" },
  },
  {
    id: "notebook",
    name: "Dot-grid notebook",
    blurb: "An A5 notebook with 160 pages of 100 gsm dot-grid paper that lies flat when open.",
    priceCents: 1250,
    stock: 40,
    image: { src: "https://images.unsplash.com/photo-1591195852468-03a01d1375d6", alt: "An open notebook with a pen above it" },
  },
  {
    id: "tote",
    name: "Canvas tote",
    blurb: "A heavy cotton canvas tote with an inside pocket, sized for a laptop and groceries.",
    priceCents: 2400,
    stock: 3,
    image: { src: "https://images.unsplash.com/photo-1574365569389-a10d488ca3fb", alt: "A natural canvas tote bag" },
  },
];

export function listProducts(): Product[] {
  return products;
}

export function findProduct(id: string): Product | undefined {
  return products.find((p) => p.id === id);
}
