import Sidebar from "./Sidebar";
import FloatingOrbs from "@/components/ui/FloatingOrbs";

export default function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="relative min-h-screen">
      <FloatingOrbs />
      <Sidebar />
      <div className="relative pl-64">
        <main className="mx-auto max-w-6xl px-6 py-8">{children}</main>
      </div>
    </div>
  );
}
