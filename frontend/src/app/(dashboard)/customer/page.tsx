/**
 * customer/page.tsx — Customer Dashboard
 */

'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import toast from 'react-hot-toast'
import useAuthStore from '@/store/authStore'
import useCartStore from '@/store/cartStore'
import { formatCurrency } from '@/lib/sanitize'

export default function CustomerDashboard() {
  const router = useRouter()
  const { user, logout, fetchCurrentUser, isLoading } = useAuthStore()
  const { items, totalItems, subtotal, clearCart } = useCartStore()

  useEffect(() => {
    fetchCurrentUser()
  }, [fetchCurrentUser])

  const handleLogout = async () => {
    await logout()
    toast.success('Logged out successfully')
    router.push('/login')
  }

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-orange-50">
        <div className="text-orange-600 text-xl font-medium">Loading...</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navbar */}
      <nav className="bg-white shadow-sm px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-2xl">🍽</span>
          <span className="text-xl font-bold text-orange-600">OrderOasis</span>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-gray-600 text-sm">
            👋 {user?.full_name || 'Customer'}
          </span>
          {!user?.is_email_verified && (
            <span className="bg-yellow-100 text-yellow-700 text-xs px-2 py-1 rounded-full">
              ⚠ Email not verified
            </span>
          )}
          <button
            onClick={handleLogout}
            className="text-sm text-red-500 hover:text-red-700 font-medium transition-colors"
          >
            Sign Out
          </button>
        </div>
      </nav>

      <div className="max-w-6xl mx-auto px-4 py-8">
        {/* Welcome Banner */}
        <div className="bg-gradient-to-r from-orange-500 to-amber-500 rounded-2xl p-6 text-white mb-8">
          <h1 className="text-2xl font-bold">
            Welcome back, {user?.full_name?.split(' ')[0]}! 🎉
          </h1>
          <p className="mt-1 opacity-90">What would you like to eat today?</p>
        </div>

        {/* Quick Actions */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <Link
            href="/restaurants"
            className="bg-white rounded-xl p-6 shadow-sm hover:shadow-md transition-shadow border border-gray-100 flex items-center gap-4"
          >
            <span className="text-3xl">🏪</span>
            <div>
              <h3 className="font-semibold text-gray-900">Browse Restaurants</h3>
              <p className="text-sm text-gray-500">Find your favourite food</p>
            </div>
          </Link>

          <Link
            href="/orders/my"
            className="bg-white rounded-xl p-6 shadow-sm hover:shadow-md transition-shadow border border-gray-100 flex items-center gap-4"
          >
            <span className="text-3xl">📦</span>
            <div>
              <h3 className="font-semibold text-gray-900">My Orders</h3>
              <p className="text-sm text-gray-500">Track your deliveries</p>
            </div>
          </Link>

          <Link
            href="/profile"
            className="bg-white rounded-xl p-6 shadow-sm hover:shadow-md transition-shadow border border-gray-100 flex items-center gap-4"
          >
            <span className="text-3xl">👤</span>
            <div>
              <h3 className="font-semibold text-gray-900">My Profile</h3>
              <p className="text-sm text-gray-500">Manage your account</p>
            </div>
          </Link>
        </div>

        {/* Cart Summary */}
        {items.length > 0 && (
          <div className="bg-white rounded-xl p-6 shadow-sm border border-orange-100 mb-8">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">
                🛒 Your Cart ({totalItems()} items)
              </h2>
              <button
                onClick={clearCart}
                className="text-sm text-red-500 hover:text-red-700"
              >
                Clear cart
              </button>
            </div>
            <div className="space-y-2">
              {items.map(item => (
                <div key={item.menu_item_id} className="flex justify-between text-sm">
                  <span className="text-gray-700">{item.name} × {item.quantity}</span>
                  <span className="font-medium">{formatCurrency(item.price * item.quantity)}</span>
                </div>
              ))}
            </div>
            <div className="border-t pt-3 mt-3 flex justify-between font-semibold">
              <span>Subtotal</span>
              <span className="text-orange-600">{formatCurrency(subtotal())}</span>
            </div>
            <Link
              href="/checkout"
              className="block w-full text-center bg-orange-600 text-white py-3 rounded-lg font-semibold hover:bg-orange-700 transition-colors mt-4"
            >
              Proceed to Checkout
            </Link>
          </div>
        )}

        {/* Account Info */}
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Account Details</h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-500">Email</span>
              <span className="font-medium">{user?.email}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Role</span>
              <span className="capitalize font-medium">{user?.role}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Email Verified</span>
              <span className={user?.is_email_verified ? 'text-green-600 font-medium' : 'text-yellow-600 font-medium'}>
                {user?.is_email_verified ? '✓ Verified' : '⚠ Not verified'}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">2FA</span>
              <span className={user?.is_2fa_enabled ? 'text-green-600 font-medium' : 'text-gray-400 font-medium'}>
                {user?.is_2fa_enabled ? '✓ Enabled' : 'Disabled'}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
