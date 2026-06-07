/**
 * restaurant/page.tsx — Restaurant Owner Dashboard
 */

'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import toast from 'react-hot-toast'
import useAuthStore from '@/store/authStore'
import { apiGet } from '@/lib/api'
import { formatCurrency } from '@/lib/sanitize'
import type { Restaurant } from '@/types/restaurant.types'
import type { Order } from '@/types/order.types'

export default function RestaurantDashboard() {
  const router = useRouter()
  const { user, logout, fetchCurrentUser } = useAuthStore()
  const [restaurant, setRestaurant] = useState<Restaurant | null>(null)
  const [recentOrders, setRecentOrders] = useState<Order[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const load = async () => {
      await fetchCurrentUser()
      try {
        const res = await apiGet<{ restaurant: Restaurant }>('/restaurants/my')
        setRestaurant(res.restaurant)
        if (res.restaurant) {
          const ordersRes = await apiGet<{ orders: Order[] }>(
            `/orders/restaurant/${res.restaurant.id}?per_page=5`
          )
          setRecentOrders(ordersRes.orders || [])
        }
      } catch {
        // No restaurant yet
      } finally {
        setIsLoading(false)
      }
    }
    load()
  }, [fetchCurrentUser])

  const handleLogout = async () => {
    await logout()
    toast.success('Logged out')
    router.push('/login')
  }

  const toggleOpen = async () => {
    if (!restaurant) return
    try {
      const { apiPatch } = await import('@/lib/api')
      await apiPatch(`/restaurants/${restaurant.id}`, { is_open: !restaurant.is_open })
      setRestaurant(prev => prev ? { ...prev, is_open: !prev.is_open } : null)
      toast.success(restaurant.is_open ? 'Restaurant closed' : 'Restaurant is now open!')
    } catch {
      toast.error('Failed to update status')
    }
  }

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-orange-50">
        <div className="text-orange-600 text-xl font-medium">Loading...</div>
      </div>
    )
  }

  const statusColors: Record<string, string> = {
    pending: 'bg-yellow-100 text-yellow-700',
    confirmed: 'bg-blue-100 text-blue-700',
    preparing: 'bg-purple-100 text-purple-700',
    ready: 'bg-green-100 text-green-700',
    on_the_way: 'bg-indigo-100 text-indigo-700',
    delivered: 'bg-gray-100 text-gray-700',
    cancelled: 'bg-red-100 text-red-700',
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navbar */}
      <nav className="bg-white shadow-sm px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-2xl">🍽</span>
          <span className="text-xl font-bold text-orange-600">OrderOasis</span>
          <span className="text-sm text-gray-400 ml-2">Owner Portal</span>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-gray-600 text-sm">👋 {user?.full_name}</span>
          <button onClick={handleLogout} className="text-sm text-red-500 hover:text-red-700 font-medium">
            Sign Out
          </button>
        </div>
      </nav>

      <div className="max-w-6xl mx-auto px-4 py-8">
        {!restaurant ? (
          /* No Restaurant Yet */
          <div className="bg-white rounded-2xl p-12 text-center shadow-sm">
            <span className="text-6xl">🏪</span>
            <h2 className="text-2xl font-bold text-gray-900 mt-4">
              Set up your restaurant
            </h2>
            <p className="text-gray-500 mt-2 max-w-md mx-auto">
              You haven&apos;t created a restaurant yet. Get started to receive orders.
            </p>
            <Link
              href="/restaurant/create"
              className="inline-block mt-6 bg-orange-600 text-white px-8 py-3 rounded-xl font-semibold hover:bg-orange-700 transition-colors"
            >
              Create Restaurant
            </Link>
          </div>
        ) : (
          <>
            {/* Restaurant Header */}
            <div className="bg-gradient-to-r from-orange-500 to-amber-500 rounded-2xl p-6 text-white mb-8 flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-bold">{restaurant.name}</h1>
                <p className="opacity-90 mt-1">{restaurant.city}, {restaurant.country}</p>
                {!restaurant.is_approved && (
                  <span className="bg-yellow-300 text-yellow-900 text-xs px-2 py-1 rounded-full mt-2 inline-block">
                    ⏳ Pending Admin Approval
                  </span>
                )}
              </div>
              <button
                onClick={toggleOpen}
                className={`px-6 py-3 rounded-xl font-semibold transition-colors ${
                  restaurant.is_open
                    ? 'bg-red-500 hover:bg-red-600 text-white'
                    : 'bg-green-500 hover:bg-green-600 text-white'
                }`}
              >
                {restaurant.is_open ? '🔴 Close Restaurant' : '🟢 Open Restaurant'}
              </button>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
              {[
                { label: 'Rating', value: `⭐ ${restaurant.average_rating}`, sub: `${restaurant.total_reviews} reviews` },
                { label: 'Min Order', value: formatCurrency(restaurant.minimum_order), sub: 'minimum' },
                { label: 'Delivery Fee', value: formatCurrency(restaurant.delivery_fee), sub: 'per order' },
                { label: 'Est. Time', value: `${restaurant.estimated_delivery_minutes} min`, sub: 'delivery' },
              ].map(stat => (
                <div key={stat.label} className="bg-white rounded-xl p-4 shadow-sm text-center">
                  <div className="text-xl font-bold text-gray-900">{stat.value}</div>
                  <div className="text-xs text-gray-500 mt-1">{stat.sub}</div>
                </div>
              ))}
            </div>

            {/* Quick Links */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
              <Link href="/restaurant/menu" className="bg-white rounded-xl p-5 shadow-sm hover:shadow-md transition-shadow flex items-center gap-3">
                <span className="text-2xl">📋</span>
                <div>
                  <div className="font-semibold text-gray-900">Manage Menu</div>
                  <div className="text-sm text-gray-500">Add or edit items</div>
                </div>
              </Link>
              <Link href="/restaurant/orders" className="bg-white rounded-xl p-5 shadow-sm hover:shadow-md transition-shadow flex items-center gap-3">
                <span className="text-2xl">📦</span>
                <div>
                  <div className="font-semibold text-gray-900">All Orders</div>
                  <div className="text-sm text-gray-500">View and manage orders</div>
                </div>
              </Link>
              <Link href="/restaurant/settings" className="bg-white rounded-xl p-5 shadow-sm hover:shadow-md transition-shadow flex items-center gap-3">
                <span className="text-2xl">⚙️</span>
                <div>
                  <div className="font-semibold text-gray-900">Settings</div>
                  <div className="text-sm text-gray-500">Update restaurant info</div>
                </div>
              </Link>
            </div>

            {/* Recent Orders */}
            <div className="bg-white rounded-xl shadow-sm p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Recent Orders</h2>
              {recentOrders.length === 0 ? (
                <p className="text-gray-500 text-center py-8">No orders yet</p>
              ) : (
                <div className="space-y-3">
                  {recentOrders.map(order => (
                    <div key={order.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                      <div>
                        <span className="font-medium text-gray-900">{order.order_number}</span>
                        <span className="text-sm text-gray-500 ml-2">{order.items.length} items</span>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className={`text-xs px-2 py-1 rounded-full font-medium ${statusColors[order.status] || ''}`}>
                          {order.status}
                        </span>
                        <span className="font-semibold text-orange-600">
                          {formatCurrency(order.total)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
