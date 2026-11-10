import { ImageResponse } from "next/og";
import { site } from "@/lib/site";

// The card people see when a link to this site is shared. Pages can add their own opengraph-image.
export const alt = site.name;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          padding: 80,
          background: "#f6f5f2",
          color: "#1c1b19",
        }}
      >
        <div style={{ fontSize: 88, fontWeight: 700 }}>{site.name}</div>
        <div style={{ fontSize: 36, marginTop: 24, color: "#57534e" }}>{site.description}</div>
      </div>
    ),
    size,
  );
}
