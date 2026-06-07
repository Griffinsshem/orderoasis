/**
 * page.tsx — Landing Page
 * ------------------------
 * Public home page — no auth required.
 */

import Link from 'next/link'

export default function HomePage() {
  return (
    <main className="min-h-screen bg-gradient-to-br from-orange-50 to-amber-50">
      {/* Navbar */}
      <nav className="flex items-center justify-between px-6 py-4 bg-white shadow-sm">
        <div className="flex items-center gap-2">
          <span className="text-2xl">🍽</span>
          <span className="text-xl font-bold text-orange-600">OrderOasis</span>
        </div>
        <div className="flex items-center gap-4">
          <Link
            href="/login"
            className="text-gray-600 hover:text-orange-600 font-medium transition-colors"
          >
            Sign In
          </Link>
          <Link
            href="/register"
            className="bg-orange-600 text-white px-4 py-2 rounded-lg hover:bg-orange-700 transition-colors font-medium"
          >
            Get Started
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="flex flex-col items-center justify-center text-center px-4 py-24 gap-6">
        <h1 className="text-5xl font-bold text-gray-900 max-w-2xl leading-tight">
          Premium Food Delivery,{' '}
          <span className="text-orange-600">At Your Doorstep</span>
        </h1>
        <p className="text-xl text-gray-600 max-w-xl">
          Order from the best restaurants in your city. Fast, fresh, and secure.
        </p>
        <div className="flex gap-4 mt-4">
          <Link
            href="/register"
            className="bg-orange-600 text-white px-8 py-3 rounded-xl text-lg font-semibold hover:bg-orange-700 transition-colors shadow-lg"
          >
            Order Now
          </Link>
          <Link
            href="/login"
            className="border-2 border-orange-600 text-orange-600 px-8 py-3 rounded-xl text-lg font-semibold hover:bg-orange-50 transition-colors"
          >
            Sign In
          </Link>
        </div>
      </section>

      {/* Features */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-8 px-8 py-16 max-w-5xl mx-auto">
        {[
          { icon: '⚡', title: 'Fast Delivery', desc: 'Get your food in 30 minutes or less' },
          { icon: '🔒', title: 'Secure Payments', desc: 'PCI-DSS compliant Stripe payments' },
          { icon: '🍽', title: 'Premium Restaurants', desc: 'Curated selection of top restaurants' },
        ].map((feature) => (
          <div key={feature.title} className="bg-white rounded-2xl p-6 shadow-sm text-center">
            <div className="text-4xl mb-3">{feature.icon}</div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">{feature.title}</h3>
            <p className="text-gray-600">{feature.desc}</p>
          </div>
        ))}
      </section>
    </main>
  )
}
