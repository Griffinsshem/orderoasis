/**
 * validators.ts — Zod Validation Schemas
 * ----------------------------------------
 * Frontend validation schemas that match backend Marshmallow schemas.
 * Used with react-hook-form via @hookform/resolvers/zod.
 * Catches errors BEFORE sending to the API.
 */

import { z } from 'zod'

// ── AUTH SCHEMAS ── 

export const loginSchema = z.object({
  email: z
    .string()
    .min(1, 'Email is required')
    .email('Please enter a valid email address')
    .max(254),
  password: z
    .string()
    .min(1, 'Password is required')
    .max(128),
  totp_code: z
    .string()
    .length(6, 'Code must be 6 digits')
    .optional()
    .or(z.literal('')),
})

export const registerSchema = z.object({
  full_name: z
    .string()
    .min(2, 'Name must be at least 2 characters')
    .max(100, 'Name must be less than 100 characters')
    .regex(/^[a-zA-Z\s'-]+$/, 'Name contains invalid characters'),
  email: z
    .string()
    .min(1, 'Email is required')
    .email('Please enter a valid email address')
    .max(254),
  password: z
    .string()
    .min(8, 'Password must be at least 8 characters')
    .max(128)
    .regex(/[A-Z]/, 'Must contain at least one uppercase letter')
    .regex(/[a-z]/, 'Must contain at least one lowercase letter')
    .regex(/[0-9]/, 'Must contain at least one number')
    .regex(/[!@#$%^&*(),.?":{}|<>]/, 'Must contain at least one special character'),
  confirm_password: z.string().min(1, 'Please confirm your password'),
  role: z.enum(['customer', 'restaurant_owner']).default('customer'),
}).refine(data => data.password === data.confirm_password, {
  message: 'Passwords do not match',
  path: ['confirm_password'],
})

export const forgotPasswordSchema = z.object({
  email: z.string().min(1, 'Email is required').email('Invalid email address'),
})

export const resetPasswordSchema = z.object({
  new_password: z
    .string()
    .min(8, 'Password must be at least 8 characters')
    .regex(/[A-Z]/, 'Must contain at least one uppercase letter')
    .regex(/[a-z]/, 'Must contain at least one lowercase letter')
    .regex(/[0-9]/, 'Must contain at least one number')
    .regex(/[!@#$%^&*(),.?":{}|<>]/, 'Must contain at least one special character'),
  confirm_password: z.string().min(1, 'Please confirm your password'),
}).refine(data => data.new_password === data.confirm_password, {
  message: 'Passwords do not match',
  path: ['confirm_password'],
})

// ── ORDER SCHEMAS ── 

export const placeOrderSchema = z.object({
  delivery_address: z
    .string()
    .min(5, 'Please enter your full delivery address')
    .max(255),
  delivery_city: z
    .string()
    .min(2, 'Please enter your city')
    .max(100),
  delivery_notes: z
    .string()
    .max(300, 'Notes too long')
    .optional(),
  payment_method: z.enum(['stripe', 'mpesa']).default('stripe'),
})

// ── PROFILE SCHEMAS ── 

export const updateProfileSchema = z.object({
  full_name: z
    .string()
    .min(2, 'Name must be at least 2 characters')
    .max(100)
    .optional(),
  phone_number: z
    .string()
    .min(10, 'Please enter a valid phone number')
    .max(20)
    .optional()
    .or(z.literal('')),
})

// ── TYPE EXPORTS ── 
export type LoginFormData = z.infer<typeof loginSchema>
export type RegisterFormData = z.infer<typeof registerSchema>
export type ForgotPasswordFormData = z.infer<typeof forgotPasswordSchema>
export type ResetPasswordFormData = z.infer<typeof resetPasswordSchema>
export type PlaceOrderFormData = z.infer<typeof placeOrderSchema>
export type UpdateProfileFormData = z.infer<typeof updateProfileSchema>
