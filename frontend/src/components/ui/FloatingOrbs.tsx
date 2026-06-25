"use client";

export default function FloatingOrbs() {
  return (
    <div className="pointer-events-none fixed inset-0 overflow-hidden" aria-hidden>
      <div className="animate-float absolute -left-20 top-20 h-72 w-72 rounded-full bg-indigo-600/20 blur-3xl" />
      <div className="animate-float-delayed absolute right-0 top-1/3 h-96 w-96 rounded-full bg-purple-600/15 blur-3xl" />
      <div className="animate-float absolute bottom-10 left-1/3 h-64 w-64 rounded-full bg-cyan-500/10 blur-3xl" />
    </div>
  );
}
