import "./globals.css";

export const metadata = { title: "Policy Assessment" };

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-100 text-slate-900">
        <header className="bg-slate-900 px-6 py-4 font-semibold text-white">Policy Assessment</header>
        <main className="mx-auto max-w-3xl p-6">{children}</main>
      </body>
    </html>
  );
}
