"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { ShoppingBag, Menu, X, User, LogOut, ChefHat, LayoutDashboard } from "lucide-react";
import { useCart } from "@/store/cart";
import { useAuth } from "@/store/auth";
import { post } from "@/lib/api";
import { cn } from "@/lib/utils";
import toast from "react-hot-toast";

const NAV_LINKS = [
  { href: "/restaurants", label: "Restaurants" },
  { href: "/orders",      label: "My Orders" },
];

export function Navbar() {
  const [scrolled,     setScrolled]     = useState(false);
  const [menuOpen,     setMenuOpen]     = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);

  const pathname     = usePathname();
  const router       = useRouter();
  const { itemCount, openCart } = useCart();
  const { user, setUser } = useAuth();

  const count = itemCount();

  /* Scroll detection */
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  /* Close menus on route change */
  useEffect(() => {
    setMenuOpen(false);
    setUserMenuOpen(false);
  }, [pathname]);

  async function handleLogout() {
    try {
      await post("/auth/logout");
      setUser(null);
      router.push("/");
      toast.success("Signed out successfully");
    } catch {
      toast.error("Could not sign out");
    }
  }

  return (
    <>
      <motion.header
        initial={{ y: -80 }}
        animate={{ y: 0 }}
        transition={{ duration: 0.5, ease: [0.19, 1, 0.22, 1] }}
        className={cn(
          "fixed top-0 inset-x-0 z-50 transition-all duration-500",
          scrolled
            ? "bg-obsidian-950/95 backdrop-blur-xl border-b border-white/[0.06] shadow-[0_4px_24px_rgba(0,0,0,0.6)]"
            : "bg-transparent"
        )}
      >
        <nav className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          {/* Logo */}
          <Link href="/" className="flex items-center gap-2 group">
            <div className="w-8 h-8 rounded-lg bg-gold-shimmer flex items-center justify-center shadow-gold-sm group-hover:shadow-gold-md transition-shadow duration-300">
              <ChefHat size={16} className="text-obsidian-950" />
            </div>
            <span className="font-display font-bold text-xl tracking-tight">
              Order<span className="text-gradient-gold">Oasis</span>
            </span>
          </Link>

          {/* Desktop nav */}
          <div className="hidden md:flex items-center gap-1">
            {NAV_LINKS.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className={cn(
                  "px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200",
                  pathname.startsWith(link.href)
                    ? "text-gold-400 bg-gold-500/10"
                    : "text-white/60 hover:text-white hover:bg-white/[0.06]"
                )}
              >
                {link.label}
              </Link>
            ))}
          </div>

          {/* Right side */}
          <div className="flex items-center gap-2">
            {/* Cart button */}
            <button
              onClick={openCart}
              className="relative p-2.5 rounded-xl glass hover:glass-gold transition-all duration-200 group"
              aria-label={`Cart (${count} items)`}
            >
              <ShoppingBag
                size={20}
                className="text-white/70 group-hover:text-gold-400 transition-colors duration-200"
              />
              <AnimatePresence>
                {count > 0 && (
                  <motion.span
                    key="badge"
                    initial={{ scale: 0, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    exit={{ scale: 0, opacity: 0 }}
                    className="absolute -top-1 -right-1 w-5 h-5 bg-gold-shimmer rounded-full text-[10px] font-bold text-obsidian-950 flex items-center justify-center shadow-gold-sm"
                  >
                    {count > 9 ? "9+" : count}
                  </motion.span>
                )}
              </AnimatePresence>
            </button>

            {/* User menu */}
            {user ? (
              <div className="relative hidden md:block">
                <button
                  onClick={() => setUserMenuOpen((v) => !v)}
                  className="flex items-center gap-2 px-3 py-2 rounded-xl glass hover:glass-gold transition-all duration-200 group"
                >
                  <div className="w-6 h-6 rounded-full bg-gold-shimmer flex items-center justify-center">
                    <span className="text-[11px] font-bold text-obsidian-950">
                      {user.full_name[0].toUpperCase()}
                    </span>
                  </div>
                  <span className="text-sm text-white/70 group-hover:text-white">
                    {user.full_name.split(" ")[0]}
                  </span>
                </button>

                <AnimatePresence>
                  {userMenuOpen && (
                    <motion.div
                      initial={{ opacity: 0, y: 8, scale: 0.96 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      exit={{ opacity: 0, y: 8, scale: 0.96 }}
                      transition={{ duration: 0.15 }}
                      className="absolute right-0 top-full mt-2 w-52 glass rounded-2xl border border-white/[0.08] shadow-[0_8px_32px_rgba(0,0,0,0.6)] p-1.5 overflow-hidden"
                    >
                      {user.role === "restaurant_owner" && (
                        <Link
                          href="/dashboard"
                          className="flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm text-white/70 hover:text-gold-400 hover:bg-gold-500/10 transition-all duration-150"
                        >
                          <LayoutDashboard size={15} />
                          Dashboard
                        </Link>
                      )}
                      <Link
                        href="/profile"
                        className="flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm text-white/70 hover:text-white hover:bg-white/[0.06] transition-all duration-150"
                      >
                        <User size={15} />
                        Profile
                      </Link>
                      <div className="my-1 h-px bg-white/[0.06]" />
                      <button
                        onClick={handleLogout}
                        className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm text-red-400/80 hover:text-red-400 hover:bg-red-500/10 transition-all duration-150"
                      >
                        <LogOut size={15} />
                        Sign out
                      </button>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            ) : (
              <div className="hidden md:flex items-center gap-2">
                <Link href="/auth/login" className="btn-ghost text-sm px-4 py-2">
                  Sign in
                </Link>
                <Link href="/auth/register" className="btn-gold text-sm px-4 py-2">
                  Get started
                </Link>
              </div>
            )}

            {/* Mobile hamburger */}
            <button
              onClick={() => setMenuOpen((v) => !v)}
              className="md:hidden p-2.5 rounded-xl glass hover:glass-gold transition-all duration-200"
              aria-label="Toggle menu"
            >
              {menuOpen ? (
                <X size={20} className="text-white/70" />
              ) : (
                <Menu size={20} className="text-white/70" />
              )}
            </button>
          </div>
        </nav>

        {/* Mobile menu */}
        <AnimatePresence>
          {menuOpen && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.3, ease: [0.19, 1, 0.22, 1] }}
              className="md:hidden overflow-hidden border-t border-white/[0.06]"
              style={{ background: "rgba(4,4,10,0.98)" }}
            >
              <div className="px-4 py-4 space-y-1">
                {NAV_LINKS.map((link) => (
                  <Link
                    key={link.href}
                    href={link.href}
                    className={cn(
                      "flex items-center px-4 py-3 rounded-xl text-sm font-medium transition-all duration-150",
                      pathname.startsWith(link.href)
                        ? "text-gold-400 bg-gold-500/10"
                        : "text-white/60 hover:text-white hover:bg-white/[0.06]"
                    )}
                  >
                    {link.label}
                  </Link>
                ))}
                {!user && (
                  <div className="flex flex-col gap-2 pt-3">
                    <Link href="/auth/login" className="btn-ghost w-full text-center">
                      Sign in
                    </Link>
                    <Link href="/auth/register" className="btn-gold w-full text-center">
                      Get started
                    </Link>
                  </div>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.header>

      {/* Overlay to close user menu */}
      {userMenuOpen && (
        <div
          className="fixed inset-0 z-40"
          onClick={() => setUserMenuOpen(false)}
        />
      )}
    </>
  );
}
