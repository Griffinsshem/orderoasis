/* ------------------------------------------------------------------ */
/* Shared TypeScript interfaces for OrderOasis                         */
/* ------------------------------------------------------------------ */

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name?: string;
  phone?: string | null;
  role: "customer" | "restaurant_owner" | "driver" | "admin";
  is_email_verified?: boolean;
  totp_enabled?: boolean;
  created_at?: string;
}

export interface Restaurant {
  id: string;
  name: string;
  slug: string;
  description: string;
  cuisine_type: string;
  address: string;
  city: string;
  latitude: number | null;
  longitude: number | null;
  phone: string;
  email: string | null;
  logo_url: string | null;
  cover_url: string | null;
  rating: number;
  review_count: number;
  is_active: boolean;
  is_verified: boolean;
  opening_hours: Record<string, { open: string; close: string }>;
  delivery_fee: number;
  min_order: number;
  avg_delivery_minutes: number;
  owner_id: string;
  created_at: string;
}

export interface MenuItem {
  id: string;
  restaurant_id: string;
  name: string;
  description: string;
  price: number;
  category: string;
  image_url: string | null;
  is_available: boolean;
  is_vegetarian: boolean;
  is_vegan: boolean;
  is_gluten_free: boolean;
  is_spicy: boolean;
  created_at: string;
}

export type OrderStatus =
  | "pending"
  | "confirmed"
  | "preparing"
  | "out_for_delivery"
  | "delivered"
  | "cancelled"
  | "refunded";

export interface OrderItem {
  id: string;
  menu_item_id: string;
  quantity: number;
  unit_price: number;
  subtotal: number;
  name_snapshot: string;
  price_snapshot: number;
  special_instructions: string | null;
}

export interface DeliveryAddress {
  street: string;
  city: string;
  country: string;
  latitude: number | null;
  longitude: number | null;
  instructions: string | null;
}

export interface Order {
  id: string;
  restaurant_id: string;
  restaurant_name: string;
  customer_id: string;
  status: OrderStatus;
  items: OrderItem[];
  subtotal: number;
  tax_amount: number;
  delivery_fee: number;
  total_amount: number;
  delivery_address: DeliveryAddress;
  special_instructions: string | null;
  created_at: string;
  updated_at: string;
}

/* ------------------------------------------------------------------ */
/* Cart (client-side only)                                             */
/* ------------------------------------------------------------------ */
export interface CartItem {
  menuItem: MenuItem;
  quantity: number;
  restaurantId: string;
  restaurantName: string;
}

/* ------------------------------------------------------------------ */
/* API response shapes                                                  */
/* ------------------------------------------------------------------ */
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
}

export interface AuthResponse {
  user?: User;
  message?: string;
  requires_2fa?: boolean;
}

export interface ApiError {
  error: string;
  details?: Record<string, string[]>;
}
