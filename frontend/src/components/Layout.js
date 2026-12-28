import React, { useEffect } from "react";
import { Outlet, useLocation } from "react-router-dom";
import Header from "@/components/Header";
import Footer from "@/components/Footer";
import { LanguageProvider, LanguageNotice } from "@/context/LanguageContext";

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo(0, 0); }, [pathname]);
  return null;
}

export default function Layout() {
  return (
    <LanguageProvider>
      <div className="nx-public-site min-h-screen flex flex-col bg-white">
        <ScrollToTop />
        <Header />
        <LanguageNotice />
        <main className="flex-1"><Outlet /></main>
        <Footer />
      </div>
    </LanguageProvider>
  );
}
