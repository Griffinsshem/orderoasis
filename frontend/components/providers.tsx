"use client";

import { useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "react-hot-toast";
import "@/lib/zod-setup";
import { StoreHydrator } from "@/components/store-hydrator";

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 60 * 1000,
            retry: 1,
            refetchOnWindowFocus: false,
          },
        },
      })
  );

  return (
    <QueryClientProvider client={queryClient}>
      <StoreHydrator />
      {children}
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 4000,
          style: {
            background: "#0c0c18",
            color: "#f8f8f4",
            border: "1px solid rgba(245,158,11,0.3)",
            borderRadius: "12px",
            fontFamily: "var(--font-body)",
            fontSize: "14px",
            padding: "14px 18px",
            boxShadow: "0 4px 24px rgba(0,0,0,0.5)",
          },
          success: {
            iconTheme: { primary: "#f59e0b", secondary: "#04040a" },
          },
          error: {
            iconTheme: { primary: "#ef4444", secondary: "#04040a" },
          },
        }}
      />
    </QueryClientProvider>
  );
}
