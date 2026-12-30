import "./globals.css";

export const metadata = { title: "Policy Assessment" };

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-linear-to-br from-slate-50 via-indigo-50 to-teal-50 text-slate-900">
        <header className="bg-linear-to-r from-slate-900 via-indigo-900 to-teal-800 px-4 py-4 font-semibold text-white sm:px-6">Policy Assessment</header>
        <main className="mx-auto max-w-3xl p-4 sm:p-6">{children}</main>
      </body>
    </html>
  );
}
