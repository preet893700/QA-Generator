'use client';

import { Inter, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";
import Sidebar from "@/components/layout/Sidebar";
import { usePathname } from "next/navigation";

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
});

const jakarta = Plus_Jakarta_Sans({
  variable: "--font-jakarta",
  subsets: ["latin"],
});

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const pathname = usePathname();
  const isHomePage = pathname === "/";

  return (
    <html lang="en">
      <body className={`${inter.variable} ${jakarta.variable} antialiased`}>

        {isHomePage ? (
          <div className="min-h-screen">
            {children}
          </div>
        ) : (
          <div className="flex">
            <Sidebar />
            <div className="flex-1 min-h-screen">
              {children}
            </div>
          </div>
        )}
      </body>
    </html>
  );
}
