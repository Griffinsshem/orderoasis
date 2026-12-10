import { ImageResponse } from "next/og";
import { BrandMark } from "@/lib/brand";

export const alt = "OrderOasis — Premium food delivery in Nairobi";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          background: "linear-gradient(135deg, #04040a 0%, #14100a 100%)",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          padding: "0 90px",
          color: "#ffffff",
        }}
      >
        <div style={{ display: "flex", alignItems: "center" }}>
          <BrandMark size={120} />
          <div style={{ display: "flex", fontSize: 84, fontWeight: 800, marginLeft: 32 }}>
            Order<span style={{ color: "#fbbf24" }}>Oasis</span>
          </div>
        </div>
        <div style={{ display: "flex", fontSize: 56, fontWeight: 700, marginTop: 64 }}>
          Culinary excellence, delivered.
        </div>
        <div style={{ display: "flex", fontSize: 32, color: "#a1a1aa", marginTop: 24 }}>
          Premium food delivery in Nairobi
        </div>
      </div>
    ),
    size
  );
}
