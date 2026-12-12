import { z } from "zod";

/**
 * Must match backend `is_strong_password`: 12+ characters with an uppercase
 * letter, a lowercase letter, a digit and one of !@#$%^&*(),.?":{}|<>
 */
export const SPECIAL_CHARS = /[!@#$%^&*(),.?":{}|<>]/;

export const passwordSchema = z
  .string()
  .min(12, "Use at least 12 characters")
  .regex(/[A-Z]/, "Add an uppercase letter")
  .regex(/[a-z]/, "Add a lowercase letter")
  .regex(/[0-9]/, "Add a number")
  .regex(SPECIAL_CHARS, "Add a symbol, for example ! @ # $ %");

export const PASSWORD_HINT = "12+ characters with upper and lower case, a number and a symbol";
