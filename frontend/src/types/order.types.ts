export type OrderStatus =
  | 'pending'
  | 'confirmed'
  | 'preparing'
  | 'ready'
  | 'on_the_way'
  | 'delivered'
  | 'cancelled'
  | 'refunded';

export interface OrderItem {
  id: number;
  menu_item_id: number | null;
  item_name: string;
  item_price: number;
  quantity: number;
  line_total: number;
  special_instructions: string | null;
}

export interface Order {
  id: number;
  order_number: string;
  status: OrderStatus;
  subtotal: number;
  delivery_fee: number;
  total: number;
  delivery_address: string;
  delivery_city: string;
  delivery_notes: string | null;
  is_paid: boolean;
  payment_method: string | null;
  estimated_delivery_at: string | null;
  delivered_at: string | null;
  created_at: string;
  items: OrderItem[];
}

export interface CartItem {
  menu_item_id: number;
  name: string;
  price: number;
  quantity: number;
  special_instructions?: string;
}

export interface Cart {
  restaurant_id: number | null;
  items: CartItem[];
}

export interface PlaceOrderPayload {
  restaurant_id: number;
  items: {
    menu_item_id: number;
    quantity: number;
    special_instructions?: string;
  }[];
  delivery_address: string;
  delivery_city: string;
  delivery_notes?: string;
  payment_method?: string;
}
