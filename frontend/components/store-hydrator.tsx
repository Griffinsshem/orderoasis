"use client";

import { useEffect } from "react";
import { useAuth } from "@/store/auth";
import { useCart } from "@/store/cart";

/**
 * Loads the saved login state and cart from the browser after the first paint.
 * Reading them during the first render makes the client HTML differ from the
 * server HTML (the server has no access to browser storage), which React reports
 * as a hydration error.
 */
export function StoreHydrator() {
  useEffect(() => {
    void useAuth.persist.rehydrate();
    void useCart.persist.rehydrate();
  }, []);
  return null;
}
