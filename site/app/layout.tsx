import type { Metadata } from 'next';
export const metadata: Metadata = {
  title: 'Undertaking',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
