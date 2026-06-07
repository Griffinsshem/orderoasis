export type UserRole = 'customer' | 'restaurant_owner' | 'admin';

export interface User {
  id: number;
  email: string;
  full_name: string;
  phone_number: string | null;
  role: UserRole;
  is_active: boolean;
  is_email_verified: boolean;
  is_2fa_enabled: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface AuthState {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
}

export interface LoginCredentials {
  email: string;
  password: string;
  totp_code?: string;
}

export interface RegisterCredentials {
  full_name: string;
  email: string;
  password: string;
  role?: UserRole;
}

export interface AuthResponse {
  message: string;
  user: User;
}

export interface ApiError {
  error: string;
  message: string;
  messages?: Record<string, string[]>;
}
