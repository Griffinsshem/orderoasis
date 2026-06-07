export interface Restaurant {
  id: number;
  name: string;
  description: string | null;
  phone_number: string | null;
  email: string | null;
  address_line1: string;
  city: string;
  country: string;
  logo_url: string | null;
  cover_image_url: string | null;
  cuisine_type: string | null;
  minimum_order: number;
  delivery_fee: number;
  estimated_delivery_minutes: number;
  is_active: boolean;
  is_open: boolean;
  is_approved: boolean;
  average_rating: number;
  total_reviews: number;
  created_at: string;
}

export interface MenuItem {
  id: number;
  restaurant_id: number;
  name: string;
  description: string | null;
  category: string;
  price: number;
  image_url: string | null;
  is_available: boolean;
  is_vegetarian: boolean;
  is_vegan: boolean;
  is_gluten_free: boolean;
  preparation_time_minutes: number;
}

export interface PaginatedResponse<T> {
  items?: T[];
  restaurants?: T[];
  total: number;
  pages: number;
  current_page: number;
}
