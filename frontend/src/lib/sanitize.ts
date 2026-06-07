/**
 * sanitize.ts — Input Sanitization Helpers
 * ------------------------------------------
 * Frontend sanitization — last line of defence before rendering
 * any user-generated content in the DOM.
 * Uses DOMPurify to strip XSS payloads from strings.
 */

import DOMPurify from 'dompurify'

export const sanitizeHtml = (dirty: string): string => {
  if (typeof window === 'undefined') return dirty
  return DOMPurify.sanitize(dirty, {
    ALLOWED_TAGS: ['b', 'i', 'em', 'strong', 'p', 'br'],
    ALLOWED_ATTR: [],
  })
}

export const sanitizeText = (dirty: string): string => {
  if (typeof window === 'undefined') return dirty
  return DOMPurify.sanitize(dirty, { ALLOWED_TAGS: [], ALLOWED_ATTR: [] })
}

export const sanitizeUrl = (url: string): string => {
  if (!url) return ''
  const blocked = ['javascript:', 'data:', 'vbscript:']
  const lower = url.toLowerCase().trim()
  if (blocked.some(protocol => lower.startsWith(protocol))) {
    return ''
  }
  return url
}

export const formatCurrency = (amount: number): string => {
  return new Intl.NumberFormat('en-KE', {
    style: 'currency',
    currency: 'KES',
    minimumFractionDigits: 0,
  }).format(amount)
}

export const formatDate = (dateString: string): string => {
  return new Date(dateString).toLocaleDateString('en-KE', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}
