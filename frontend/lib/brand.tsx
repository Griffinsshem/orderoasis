/** Brand mark used by generated icons (apple-icon, Open Graph image). */
export function BrandMark({ size }: { size: number }) {
  return (
    <div
      style={{
        width: size,
        height: size,
        borderRadius: size * 0.22,
        background: "linear-gradient(135deg, #fbbf24 0%, #d97706 100%)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <svg width={size * 0.66} height={size * 0.66} viewBox="0 0 64 64">
        <g fill="#04040a">
          <circle cx="21" cy="26" r="10" />
          <circle cx="32" cy="20" r="11" />
          <circle cx="43" cy="26" r="10" />
          <rect x="19" y="30" width="26" height="20" rx="2" />
        </g>
        <rect x="19" y="43" width="26" height="3" fill="#d97706" />
      </svg>
    </div>
  );
}
