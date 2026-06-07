/**
 * layout.tsx — Root Layout
 * -------------------------
 * Wraps every page in the app.
 * Sets up: fonts, metadata, React Query provider, Toaster.
 */

import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'
import Providers from './providers'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: {
    default: 'OrderOasis — Premium Food Delivery',
    template: '%s | OrderOasis',
  },
  description: 'Order food from the best restaurants near you.',
  keywords: ['food delivery', 'restaurant', 'order food', 'Kenya'],
  authors: [{ name: 'OrderOasis' }],
  robots: 'index, follow',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <Providers>
          {children}
        </Providers>
      </body>
    </html>
  )
}
