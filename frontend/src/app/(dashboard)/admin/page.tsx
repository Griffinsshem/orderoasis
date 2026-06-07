/**
 * admin/page.tsx — Admin Dashboard
 */

'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import toast from 'react-hot-toast'
import useAuthStore from '@/store/authStore'
import { apiGet, apiPost, getErrorMessage } from '@/lib/api'
import type { Restaurant } from '@/types/restaurant.types'
import type { User } from '@/types/auth.types'

interface Stats {
  total_users: number
  total_restaurants: number
  pending_restaurants: number
  total_orders: number
}

export default function AdminDashboard() {
  const router = useRouter()
  const { user, logout, fetchCurrentUser } = useAuthStore()
  const [pendingRestaurants, setPendingRestaurants] = useState<Restaurant[]>([])
  const [recentUsers, setRecentUsers] = useState<User[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const load = async () => {
      await fetchCurrentUser()
      try {
        // Load pending restaurants and recent users in parallel
        const [restaurantsRes, usersRes] = await Promise.all([
          apiGet<{ restaurants: Restaurant[]; total: number }>('/restaurants/?per_page=50'),
          apiGet<{ users: User[]; total: number }>('/users/?per_page=10'),
        ])
        // Filter pending (not approved)
        const pending = (restaurantsRes.restaurants || []).filter(r => !r.is_approved)
        setPendingRestaurants(pending)
        setRecentUsers(usersRes.users || [])
      } catch {
        toast.error('Failed to load dashboard data')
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

  const approveRestaurant = async (restaurantId: number) => {
    try {
      await apiPost(`/restaurants/${restaurantId}/approve`)
      setPendingRestaurants(prev => prev.filter(r => r.id !== restaurantId))
      toast.success('Restaurant approved!')
    } catch (error) {
      toast.error(getErrorMessage(error))
    }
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
          <span className="bg-red-100 text-red-600 text-xs px-2 py-1 rounded-full ml-2 font-medium">
            Admin
          </span>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-gray-600 text-sm">👋 {user?.full_name}</span>
          <button
            onClick={handleLogout}
            className="text-sm text-red-500 hover:text-red-700 font-medium"
          >
            Sign Out
          </button>
        </div>
      </nav>

      <div className="max-w-6xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="bg-gradient-to-r from-red-500 to-orange-500 rounded-2xl p-6 text-white mb-8">
          <h1 className="text-2xl font-bold">Admin Control Panel</h1>
          <p className="opacity-90 mt-1">Manage the OrderOasis platform</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {[
            { label: 'Pending Approvals', value: pendingRestaurants.length, icon: '⏳', color: 'text-yellow-600' },
            { label: 'Recent Users', value: recentUsers.length, icon: '👥', color: 'text-blue-600' },
            { label: 'Active Admins', value: recentUsers.filter(u => u.role === 'admin').length, icon: '🛡', color: 'text-red-600' },
            { label: 'Owners', value: recentUsers.filter(u => u.role === 'restaurant_owner').length, icon: '🏪', color: 'text-green-600' },
          ].map(stat => (
            <div key={stat.label} className="bg-white rounded-xl p-5 shadow-sm text-center">
              <div className="text-3xl">{stat.icon}</div>
              <div className={`text-2xl font-bold mt-2 ${stat.color}`}>{stat.value}</div>
              <div className="text-xs text-gray-500 mt-1">{stat.label}</div>
            </div>
          ))}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {/* Pending Restaurant Approvals */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
              ⏳ Pending Approvals
              {pendingRestaurants.length > 0 && (
                <span className="bg-yellow-100 text-yellow-700 text-xs px-2 py-1 rounded-full">
                  {pendingRestaurants.length}
                </span>
              )}
            </h2>
            {pendingRestaurants.length === 0 ? (
              <p className="text-gray-500 text-center py-8">
                ✅ No pending approvals
              </p>
            ) : (
              <div className="space-y-3">
                {pendingRestaurants.map(restaurant => (
                  <div
                    key={restaurant.id}
                    className="flex items-center justify-between p-3 bg-yellow-50 rounded-lg border border-yellow-100"
                  >
                    <div>
                      <div className="font-medium text-gray-900">{restaurant.name}</div>
                      <div className="text-sm text-gray-500">{restaurant.city}</div>
                    </div>
                    <button
                      onClick={() => approveRestaurant(restaurant.id)}
                      className="bg-green-600 text-white text-sm px-4 py-2 rounded-lg hover:bg-green-700 transition-colors font-medium"
                    >
                      Approve
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Recent Users */}
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">👥 Recent Users</h2>
            {recentUsers.length === 0 ? (
              <p className="text-gray-500 text-center py-8">No users found</p>
            ) : (
              <div className="space-y-3">
                {recentUsers.map(u => (
                  <div
                    key={u.id}
                    className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                  >
                    <div>
                      <div className="font-medium text-gray-900">{u.full_name}</div>
                      <div className="text-sm text-gray-500">{u.email}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`text-xs px-2 py-1 rounded-full font-medium ${
                        u.role === 'admin'
                          ? 'bg-red-100 text-red-700'
                          : u.role === 'restaurant_owner'
                          ? 'bg-blue-100 text-blue-700'
                          : 'bg-gray-100 text-gray-700'
                      }`}>
                        {u.role}
                      </span>
                      {!u.is_active && (
                        <span className="text-xs bg-red-100 text-red-600 px-2 py-1 rounded-full">
                          Banned
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
